"""API Client for Dalibor Farny Nixie Clock."""
from __future__ import annotations

import asyncio
import logging
import random
import time
from typing import Any

from aiohttp import ClientError, ClientResponseError, ClientSession, ClientTimeout

from .const import API_URL, CLIENT_ID, CLIENT_SECRET

_LOGGER = logging.getLogger(__name__)

# HTTP status codes that are worth retrying (server busy / device timeout)
RETRY_STATUSES = {408, 429, 500, 502, 503, 504}
MAX_RETRIES = 3
BACKOFF_BASE = 2.0  # seconds: 2, 4, 8 (+ jitter)
MAX_BACKOFF = 30.0
REQUEST_TIMEOUT = ClientTimeout(total=20)
# Minimum pause between two consecutive requests, to not hammer the cloud/device
MIN_REQUEST_INTERVAL = 0.5


class DaliborFarnyAPIError(Exception):
    """Generic API error."""


class DaliborFarnyAuthError(DaliborFarnyAPIError):
    """Authentication failed."""


class _RetryableError(Exception):
    """Internal: transient error, request should be retried."""

    def __init__(self, message: str, retry_after: float | None = None) -> None:
        super().__init__(message)
        self.retry_after = retry_after


class DaliborFarnyAPI:
    """API client for Dalibor Farny Nixie Clock."""

    def __init__(self, session: ClientSession, email: str, password: str) -> None:
        """Initialize the API client."""
        self.session = session
        self.email = email
        self.password = password
        self.access_token: str | None = None
        # Serialize all requests: the cloud forwards variable reads to the
        # clock itself, which does not cope well with parallel requests.
        self._lock = asyncio.Lock()
        self._last_request = 0.0

    # ------------------------------------------------------------------ #
    # Low level
    # ------------------------------------------------------------------ #

    async def _throttle(self) -> None:
        """Make sure there is a minimal gap between requests."""
        wait = self._last_request + MIN_REQUEST_INTERVAL - time.monotonic()
        if wait > 0:
            await asyncio.sleep(wait)
        self._last_request = time.monotonic()

    async def _raw_request(
        self,
        method: str,
        path: str,
        params: dict[str, Any] | None = None,
        data: dict[str, Any] | None = None,
    ) -> tuple[int, Any]:
        """Do one HTTP request. Raises _RetryableError on transient errors."""
        await self._throttle()
        url = f"{API_URL}{path}"
        try:
            async with self.session.request(
                method, url, params=params, data=data, timeout=REQUEST_TIMEOUT
            ) as response:
                if response.status in RETRY_STATUSES:
                    retry_after: float | None = None
                    if header := response.headers.get("Retry-After"):
                        try:
                            retry_after = float(header)
                        except ValueError:
                            retry_after = None
                    raise _RetryableError(
                        f"HTTP {response.status} for {path}", retry_after
                    )
                if response.status == 401:
                    return 401, None
                response.raise_for_status()
                return response.status, await response.json(content_type=None)
        except ClientResponseError as err:
            # Non-retryable 4xx
            raise DaliborFarnyAPIError(f"HTTP {err.status} for {path}") from err
        except (ClientError, asyncio.TimeoutError) as err:
            raise _RetryableError(f"{type(err).__name__} for {path}: {err}") from err

    async def _authenticate_locked(self) -> None:
        """Authenticate (caller must hold the lock)."""
        data = {
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
            "grant_type": "password",
            "username": self.email,
            "password": self.password,
        }
        status, result = await self._with_retries(
            lambda: self._raw_request("POST", "/oauth/token", data=data)
        )
        if status == 401 or not result or not result.get("ok"):
            raise DaliborFarnyAuthError("Authentication failed")

        self.access_token = result["data"]["access_token"]
        _LOGGER.debug("Successfully authenticated with Dalibor Farny API")

    async def _with_retries(self, func) -> tuple[int, Any]:
        """Run a request with exponential backoff on transient errors."""
        for attempt in range(MAX_RETRIES + 1):
            try:
                return await func()
            except _RetryableError as err:
                if attempt >= MAX_RETRIES:
                    raise DaliborFarnyAPIError(
                        f"{err} (gave up after {MAX_RETRIES + 1} attempts)"
                    ) from err
                delay = err.retry_after or min(
                    BACKOFF_BASE * 2**attempt, MAX_BACKOFF
                )
                delay += random.uniform(0, 1)
                _LOGGER.debug(
                    "%s - retrying in %.1fs (attempt %d/%d)",
                    err,
                    delay,
                    attempt + 1,
                    MAX_RETRIES,
                )
                await asyncio.sleep(delay)
        raise DaliborFarnyAPIError("unreachable")  # pragma: no cover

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

                status, result = await self._with_retries(call)

                if status == 401:
                    if reauthenticated:
                        raise DaliborFarnyAuthError("Access token rejected")
                    _LOGGER.debug("Access token expired, re-authenticating")
                    self.access_token = None
                    continue

                return result or {}

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #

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
