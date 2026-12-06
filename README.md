# Dalibor Farny Nixie Clock – Home Assistant Integration

Custom integration for [Home Assistant](https://www.home-assistant.io/) to monitor and control Dalibor Farny nixie clocks through the Dalibor Farny cloud API.

> This is an unofficial community project. It is not affiliated with or endorsed by Dalibor Farny.

## Supported clocks

| Product ID | Clock |
|---|---|
| 2 | Zen Nixie Clock |
| 6 | Puri Nixie Clock (4-tube) |
| 15 | Puri Nixie Clock (6-tube) |
| 3 | Nixie Machine II |
| 9 | Nixie Machine III |
| 4 | NX.2 |

Other clocks linked to your Dalibor Farny account may work as well. They are shown with the product name the API reports.

## Features

**Lights**
- **Brightness (Day)** and **Brightness (Night)**: six levels (Off, Very Low, Low, Medium, High, Full). HA brightness values are rounded to the nearest level.

**Selects**
- **Transition**: Normal, Crossfading, Slot Machine, Slot-Crossfading
- **Colon Mode**: Off, Solid, Fading
- **Date Display**: Off, Day Only, DD.MM.YY, MM.DD.YY, YY.MM.DD
- **System LED**: Always On, Off when online, Always Off
- **Daylight Saving**: Off, On, Auto
- **Timezone**: all timezones supported by the clock

**Switch**
- **24h Format**: on = 24-hour, off = 12-hour

**Sensors**
- **Status**: `online` / `offline`
- **WiFi Signal**: RSSI in dBm
- **Firmware**: clock firmware version

Each entity also has these attributes: MAC address, system firmware, product ID and clock type.

## Installation

### HACS (recommended)

1. In Home Assistant, open **HACS**.
2. Open the menu (⋮, top right) → **Custom repositories**.
3. Add `https://github.com/redneckdba/ha-dalibor-farny-nixieclock` with type **Integration**.
4. Search for **Dalibor Farny Nixie Clock** in HACS and download it.
5. Restart Home Assistant.

### Manual

1. Copy the [`custom_components/dalibor_farny_nixie`](https://github.com/redneckdba/ha-dalibor-farny-nixieclock/tree/main/custom_components/dalibor_farny_nixie) folder of this repository into `config/custom_components/` of your Home Assistant installation:

   ```
   config/
   └── custom_components/
       └── dalibor_farny_nixie/
           ├── __init__.py
           ├── api.py
           ├── config_flow.py
           ├── const.py
           ├── coordinator.py
           ├── entity.py
           ├── light.py
           ├── manifest.json
           ├── select.py
           ├── sensor.py
           ├── strings.json
           └── switch.py
   ```

2. Restart Home Assistant.

## Configuration

1. Go to **Settings → Devices & Services → Add Integration**.
2. Search for **Dalibor Farny Nixie Clock**.
3. Enter the email address and password of your Dalibor Farny account (the same one you use for the official app / user.daliborfarny.com).

The first clock found in your account is added. Your clock must be connected to WiFi and registered in your account.

## How polling works

The integration talks to the clock through the Dalibor Farny cloud. Each parameter read is forwarded to the clock itself, so the integration only reads values that are due:

| Data | Interval |
|---|---|
| Online status | 60 s |
| WiFi signal | 5 min |
| Settings (brightness, modes, timezone, …) | 15 min |
| Firmware | 6 h |

Changes made in Home Assistant are sent to the clock and shown right away, without re-reading the clock. Changes made in the official app show up after at most 15 minutes. All settings are also re-read when the clock comes back online.

You can change the intervals in `coordinator.py` (`UPDATE_INTERVAL` and `PARAMETERS`).

### Error handling

- Requests are sent one at a time, at least 0.5 s apart, with a 20 s timeout.
- Temporary errors (HTTP 408, 429, 500, 502, 503, 504, timeouts, connection errors) are retried up to 3 times. The wait grows each time (about 2, 4 and 8 s). A `Retry-After` header from the server is respected.
- An expired access token is renewed automatically.
- If a single value can't be read, its last known value is kept.
- If the API is unreachable when Home Assistant starts, Home Assistant retries the setup later on its own.
- While the clock is offline, the **Status** sensor shows `offline` and all other entities are unavailable.

## Troubleshooting

To see the API requests, retries and errors, turn on debug logging in `configuration.yaml`:

```yaml
logger:
  default: warning
  logs:
    custom_components.dalibor_farny_nixie: debug
```

| Problem | Possible cause |
|---|---|
| Setup fails with "cannot connect" | Wrong credentials, or the cloud API is down |
| "No clocks found" | The clock is not registered in this account |
| All entities unavailable, status `offline` | The clock is not connected to WiFi / the cloud |
| Change in the official app not visible | Wait up to 15 min, or reload the integration |

Found a bug or have a question? Please open an [issue](https://github.com/redneckdba/ha-dalibor-farny-nixieclock/issues) and attach the debug log.

## License

Add your license here (e.g. MIT).
