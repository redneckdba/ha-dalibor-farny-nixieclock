# Dalibor Farny Nixie Clock – Home Assistant Integration

Custom integration for [Home Assistant](https://www.home-assistant.io/) to monitor and control Dalibor Farny nixie clocks.

Since clock firmware **1.041** the clock has a [local API](https://docs.daliborfarny.com/v2/en/puri-nixie-clock/local-api): Home Assistant talks to the clock directly over your network. No account, no cloud and no internet connection are needed. Clocks with older firmware can still be connected through the [Dalibor Farny cloud API](https://docs.daliborfarny.com/v2/en/puri-nixie-clock/cloud-api).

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

The local API is documented for the Puri Nixie Clock. Other clocks with a firmware that offers the local API should work the same way. Clocks without it can be added through the cloud. Entities are only created for parameters the clock reports.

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
- **Cathode Cleaning** *(local)*: every minute, every 10 / 30 minutes, night only (03:00), off
- **Time Source** *(local)*: Automatic (internet), Manual
- **Connectivity Mode** *(local)*: Online, Offline. In offline mode the clock does not connect to the cloud, which the local connection does not need.

**Switches**
- **24h Format**: on = 24-hour, off = 12-hour
- **Leading Zero** *(local)*
- **Power Light** *(local, Nixie Machine only)*
- **Window LED** *(local, product 20 only)*

**Buttons**
- **Show Time**: leaves custom text, countdown or slot-machine mode
- **Run Cathode Cleaning**: starts the slot-machine effect now
- **Restart**: restarts the clock

**Sensors**
- **Status**: `online` / `offline`
- **WiFi Signal**: RSSI in dBm
- **Firmware**: clock firmware version
- **IP Address** *(local, diagnostic)*
- **Night Schedule** *(local)*: night-mode hours per week. Attributes show the night hours per weekday (e.g. `monday: 00:00-07:00, 22:00-24:00`) and the whole week as `schedule` (JSON, `1` = Sunday).

**Binary sensor**
- **Night Mode** *(local)*: on while the schedule uses the night brightness, at the clock's own time

Each entity also has these attributes: MAC address, system firmware, product ID and clock type.

*(local)* = only with the local connection. Through the cloud every read is forwarded to the clock, so only the original set of settings is polled there.

**Services**

| Service | What it does |
|---|---|
| `dalibor_farny_nixie.display_text` | Shows up to 8 characters on the tubes. `_` blanks a position, `:` `.` `;` control the colon tubes. Optional `timeout` in seconds until the clock shows the time again. |
| `dalibor_farny_nixie.start_countdown` | Starts a countdown (`duration`, max. 99:59:59). |
| `dalibor_farny_nixie.stopwatch` | `action`: `start`, `pause` or `reset` *(local only)*. |
| `dalibor_farny_nixie.set_night_schedule` | Sets the hours with night brightness *(local only)*, see below. |

```yaml
action: dalibor_farny_nixie.display_text
target:
  device_id: <your clock>
data:
  text: "12_34_56"
  timeout: 25
```

### Night schedule

The clock switches between **Brightness (Day)** and **Brightness (Night)** by a weekly schedule with one setting per hour.

Set the night hours for some days. The other days keep their schedule. The clock only switches on full hours. A range past midnight covers the morning and the evening of each chosen day:

```yaml
action: dalibor_farny_nixie.set_night_schedule
target:
  device_id: <your clock>
data:
  days: [monday, tuesday, wednesday, thursday, friday]
  start: "22:00"
  end: "07:00"
```

- Leave out `days` to change all days.
- Leave out `start` and `end` to turn night mode off for the chosen days.
- `start` equal to `end` (e.g. `00:00` to `00:00`) means night mode all day.

Or set the whole week at once, with 24 values per day (`1` = night) and `1` = Sunday:

```yaml
data:
  schedule:
    "1": [1,1,1,1,1,1,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1,1]
    "2": [1,1,1,1,1,1,1,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1,1]
    # ... up to "7" (Saturday)
```

The **Night Schedule** sensor shows the current schedule in the same format (attribute `schedule`).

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
           ├── brand/          (icon and logo, shown from HA 2026.3)
           ├── __init__.py
           ├── api.py
           ├── binary_sensor.py
           ├── button.py
           ├── config_flow.py
           ├── const.py
           ├── coordinator.py
           ├── entity.py
           ├── light.py
           ├── manifest.json
           ├── schedule.py
           ├── select.py
           ├── sensor.py
           ├── services.py
           ├── services.yaml
           ├── strings.json
           ├── switch.py
           └── translations/
   ```

2. Restart Home Assistant.

## Configuration

Clocks with firmware 1.041 or newer are usually found automatically (by their network name, e.g. `puri4-0095`) and show up under **Settings → Devices & Services → Discovered**.

To add a clock by hand:

1. Go to **Settings → Devices & Services → Add Integration**.
2. Search for **Dalibor Farny Nixie Clock**.
3. Choose the connection:
   - **Local network** (recommended): enter the IP address or hostname of the clock, e.g. `192.168.1.100` or `puri4-0095`. You find the IP in your router's client list or in the network info of the mobile app. Give the clock a fixed IP in your router, or rely on the automatic discovery, which updates the address when it changes.
   - **Dalibor Farny cloud**: enter the email address and password of your Dalibor Farny account. The first clock in your account is added.

Update the clock firmware in the official mobile app if the local setup reports that the clock has no local API.

### Switching from cloud to local

Existing cloud entries keep working. To switch, add the clock again with **Local network**, then delete the cloud entry. The local entry is a new device, so entity IDs get a suffix (`_2`) if the old ones still exist. Delete the cloud entry first if you want to keep the same entity IDs.

## How polling works

**Local:** every 30 s the integration reads the clock status (`/v1/info`) and all settings (`/v1/settings`) in two requests. Changes made in the app or on the clock's own settings page (`http://<clock-ip>/`) show up within 30 s. If the clock does not answer, the **Status** sensor shows `offline` and all other entities become unavailable.

**Cloud:** each parameter read is forwarded to the clock itself, so the integration only reads values that are due:

| Data | Interval |
|---|---|
| Online status | 60 s |
| WiFi signal | 5 min |
| Settings (brightness, modes, timezone, …) | 15 min |
| Firmware | 6 h |

Changes made in Home Assistant are sent to the clock and shown right away, without re-reading the clock. You can change the intervals in `coordinator.py` (`LOCAL_UPDATE_INTERVAL`, `CLOUD_UPDATE_INTERVAL` and `CLOUD_PARAMETERS`).

### Error handling

- Requests are sent one at a time. Local: 10 s timeout, up to 2 retries (about 1 and 2 s apart). Cloud: at least 0.5 s apart, 20 s timeout, up to 3 retries (about 2, 4 and 8 s apart).
- Temporary errors (HTTP 408, 429, 500, 502, 503, 504, timeouts, connection errors) are retried. A `Retry-After` header is respected.
- Cloud: an expired access token is renewed automatically. If a single value can't be read, its last known value is kept.
- If the clock or the cloud is unreachable when Home Assistant starts, Home Assistant retries the setup later on its own.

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
| Local setup fails with "cannot connect" | Wrong IP/hostname, clock not on the network, or firmware older than 1.041 |
| "The clock has no local API" | Update the clock firmware in the mobile app |
| Cloud setup fails with "invalid email or password" | Wrong credentials |
| Cloud setup fails with "cannot connect" | The cloud API is down |
| "No clocks found" | The clock is not registered in this account |
| All entities unavailable, status `offline` | Local: the clock does not answer (WiFi, IP changed). Cloud: the clock is not connected to the cloud |
| Change in the official app not visible | Local: wait up to 30 s. Cloud: wait up to 15 min, or reload the integration |

Found a bug or have a question? Please open an [issue](https://github.com/redneckdba/ha-dalibor-farny-nixieclock/issues) and attach the debug log.

## License

Add your license here (e.g. MIT).
