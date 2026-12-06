"""API clients for Dalibor Farny Nixie Clocks (local API and cloud API)."""
from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
import logging
import random
import time
from typing import Any, TypeVar

from aiohttp import ClientError, ClientResponseError, ClientSession, ClientTimeout

from .const import API_URL, CLIENT_ID, CLIENT_SECRET

_LOGGER = logging.getLogger(__name__)

_T = TypeVar("_T")

# HTTP status codes that are worth retrying (server busy / device timeout)
RETRY_STATUSES = {408, 429, 500, 502, 503, 504}
MAX_BACKOFF = 30.0

# Cloud: every read is forwarded to the clock, so be gentle
CLOUD_RETRIES = 3
CLOUD_BACKOFF = 2.0  # seconds: 2, 4, 8 (+ jitter)
CLOUD_TIMEOUT = ClientTimeout(total=20)
CLOUD_MIN_INTERVAL = 0.5

# Local: the clock is on the LAN and answers quickly
LOCAL_RETRIES = 2
LOCAL_BACKOFF = 1.0  # seconds: 1, 2 (+ jitter)
LOCAL_TIMEOUT = ClientTimeout(total=10)
LOCAL_MIN_INTERVAL = 0.1


class DaliborFarnyAPIError(Exception):
    """Generic API error."""

    def __init__(self, message: str, status: int | None = None) -> None:
        """Initialize the error."""
        super().__init__(message)
        self.status = status


class DaliborFarnyAuthError(DaliborFarnyAPIError):
    """Authentication failed (cloud only)."""


class DaliborFarnyConnectionError(DaliborFarnyAPIError):
    """The clock or the cloud could not be reached."""


class _RetryableError(Exception):
    """Internal: transient error, request should be retried."""

    def __init__(self, message: str, retry_after: float | None = None) -> None:
        super().__init__(message)
        self.retry_after = retry_after


def _retry_after(headers: Any) -> float | None:
    """Parse a Retry-After header (seconds only)."""
    if header := headers.get("Retry-After"):
        try:
            return float(header)
        except ValueError:
            return None
    return None


async def _with_retries(
    func: Callable[[], Awaitable[_T]], retries: int, backoff: float
) -> _T:
    """Run a request with exponential backoff on transient errors."""
    for attempt in range(retries + 1):
        try:
            return await func()
        except _RetryableError as err:
            if attempt >= retries:
                raise DaliborFarnyConnectionError(
                    f"{err} (gave up after {retries + 1} attempts)"
                ) from err
            delay = err.retry_after or min(backoff * 2**attempt, MAX_BACKOFF)
            delay += random.uniform(0, backoff / 2)
            _LOGGER.debug(
                "%s - retrying in %.1fs (attempt %d/%d)",
                err,
                delay,
                attempt + 1,
                retries,
            )
            await asyncio.sleep(delay)
    raise DaliborFarnyAPIError("unreachable")  # pragma: no cover


class _Throttle:
    """Keeps a minimal gap between two consecutive requests."""

    def __init__(self, interval: float) -> None:
        self._interval = interval
        self._last = 0.0

    async def wait(self) -> None:
        wait = self._last + self._interval - time.monotonic()
        if wait > 0:
            await asyncio.sleep(wait)
        self._last = time.monotonic()


# ---------------------------------------------------------------------- #
# Local API (firmware 1.041+)
# ---------------------------------------------------------------------- #


def normalize_host(host: str) -> str:
    """Strip scheme, path and whitespace from a user supplied host."""
    host = host.strip()
    for prefix in ("http://", "https://"):
        if host.lower().startswith(prefix):
            host = host[len(prefix) :]
    return host.split("/", 1)[0]


class DaliborFarnyLocalAPI:
    """Client for the local HTTP API of the clock (no authentication)."""

    def __init__(self, session: ClientSession, host: str) -> None:
        """Initialize the client."""
        self.session = session
        self.host = normalize_host(host)
        self.base_url = f"http://{self.host}"
        # The clock is a small microcontroller: one request at a time.
        self._lock = asyncio.Lock()
        self._throttle = _Throttle(LOCAL_MIN_INTERVAL)

    async def _raw_request(
        self, method: str, path: str, body: dict[str, Any] | None
    ) -> dict[str, Any]:
        await self._throttle.wait()
        url = f"{self.base_url}{path}"
        try:
            async with self.session.request(
                method, url, json=body, timeout=LOCAL_TIMEOUT
            ) as response:
                if response.status in RETRY_STATUSES:
                    raise _RetryableError(
                        f"HTTP {response.status} for {path}",
                        _retry_after(response.headers),
                    )
                try:
                    result = await response.json(content_type=None)
                except ValueError:
                    result = None
                if (
                    response.status >= 400
                    or not isinstance(result, dict)
                    or not result.get("ok")
                ):
                    message = (
                        result.get("message") if isinstance(result, dict) else None
                    )
                    raise DaliborFarnyAPIError(
                        f"HTTP {response.status} for {path}: "
                        f"{message or 'unexpected response'}",
                        response.status,
                    )
                return result
        except (ClientError, asyncio.TimeoutError) as err:
            raise _RetryableError(f"{type(err).__name__} for {url}: {err}") from err

    async def _request(
        self, method: str, path: str, body: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        async with self._lock:
            return await _with_retries(
                lambda: self._raw_request(method, path, body),
                LOCAL_RETRIES,
                LOCAL_BACKOFF,
            )

    async def get_info(self) -> dict[str, Any]:
        """Return clock, network and system status (GET /v1/info)."""
        result = await self._request("GET", "/v1/info")
        return result.get("info") or {}

    async def get_settings(self) -> dict[str, Any]:
        """Return all read-write settings (GET /v1/settings)."""
        result = await self._request("GET", "/v1/settings")
        return result.get("settings") or {}

    async def get_parameter(self, parameter: str) -> Any:
        """Read a single parameter."""
        result = await self._request("GET", f"/v1/{parameter}")
        return result.get("value")

    async def set_parameter(self, parameter: str, value: Any) -> Any:
        """Write a single parameter and return the value the clock reports."""
        result = await self._request("POST", f"/v1/{parameter}", {"value": value})
        return result.get("value", value)


# ---------------------------------------------------------------------- #
# Cloud API
# ---------------------------------------------------------------------- #


class DaliborFarnyAPI:
    """Client for the Dalibor Farny cloud API."""

    def __init__(self, session: ClientSession, email: str, password: str) -> None:
        """Initialize the API client."""
        self.session = session
        self.email = email
        self.password = password
        self.access_token: str | None = None
        # Serialize all requests: the cloud forwards variable reads to the
        # clock itself, which does not cope well with parallel requests.
        self._lock = asyncio.Lock()
        self._throttle = _Throttle(CLOUD_MIN_INTERVAL)

    async def _raw_request(
        self,
        method: str,
        path: str,
        params: dict[str, Any] | None = None,
        data: dict[str, Any] | None = None,
    ) -> tuple[int, Any]:
        """Do one HTTP request. Raises _RetryableError on transient errors."""
        await self._throttle.wait()
        url = f"{API_URL}{path}"
        try:
            async with self.session.request(
                method, url, params=params, data=data, timeout=CLOUD_TIMEOUT
            ) as response:
                if response.status in RETRY_STATUSES:
                    raise _RetryableError(
                        f"HTTP {response.status} for {path}",
                        _retry_after(response.headers),
                    )
                if response.status == 401:
                    return 401, None
                response.raise_for_status()
                return response.status, await response.json(content_type=None)
        except ClientResponseError as err:
            # Non-retryable 4xx
            raise DaliborFarnyAPIError(
                f"HTTP {err.status} for {path}", err.status
            ) from err
        except (ClientError, asyncio.TimeoutError) as err:
            raise _RetryableError(f"{type(err).__name__} for {path}: {err}") from err

    async def _retry(self, func: Callable[[], Awaitable[_T]]) -> _T:
        return await _with_retries(func, CLOUD_RETRIES, CLOUD_BACKOFF)

    async def _authenticate_locked(self) -> None:
        """Authenticate (caller must hold the lock)."""
        data = {
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
            "grant_type": "password",
            "username": self.email,
            "password": self.password,
        }
        status, result = await self._retry(
            lambda: self._raw_request("POST", "/oauth/token", data=data)
        )
        if status == 401 or not result or not result.get("ok"):
            raise DaliborFarnyAuthError("Authentication failed")

        self.access_token = result["data"]["access_token"]
        _LOGGER.debug("Successfully authenticated with Dalibor Farny API")

    async def _request(
        self, method: str, path: str, extra: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        """Authenticated request with retries and automatic re-authentication."""
        async with self._lock:
            reauthenticated = False
            while True:
                if not self.access_token:
                    await self._authenticate_locked()
                    reauthenticated = True

                payload = {
                    "client_id": CLIENT_ID,
                    "client_secret": CLIENT_SECRET,
                    "access_token": self.access_token,
                    **(extra or {}),
                }
                if method == "GET":
                    call = lambda: self._raw_request(method, path, params=payload)  # noqa: E731
                else:
                    call = lambda: self._raw_request(method, path, data=payload)  # noqa: E731

                status, result = await self._retry(call)

                if status == 401:
                    if reauthenticated:
                        raise DaliborFarnyAuthError("Access token rejected")
                    _LOGGER.debug("Access token expired, re-authenticating")
                    self.access_token = None
                    continue

                return result or {}

    async def authenticate(self) -> None:
        """Authenticate and get access token."""
        async with self._lock:
            await self._authenticate_locked()

    async def get_clocks(self) -> list[dict[str, Any]]:
        """Get list of clocks associated with the account."""
        result = await self._request("GET", "/v1/devices")
        if not result.get("ok"):
            raise DaliborFarnyAPIError("Failed to fetch clocks")
        return result["data"]

    async def is_online(self, clock_id: str) -> bool:
        """Check if clock is online."""
        result = await self._request("GET", f"/v1/devices/{clock_id}/online")
        if not result.get("ok"):
            return False
        return bool(result["data"]["value"])

    async def get_parameter(self, clock_id: str, parameter: str) -> Any:
        """Get a parameter value from the clock."""
        result = await self._request("GET", f"/v1/devices/{clock_id}/{parameter}")
        if not result.get("ok"):
            raise DaliborFarnyAPIError(f"Failed to get parameter {parameter}")
        return result["data"]["value"]

    async def set_parameter(self, clock_id: str, parameter: str, value: Any) -> bool:
        """Set a parameter value on the clock."""
        result = await self._request(
            "POST", f"/v1/devices/{clock_id}/{parameter}", {"arg": str(value)}
        )
        return bool(result.get("ok", False))
