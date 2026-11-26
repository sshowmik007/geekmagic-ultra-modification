# PC Hardware Monitor

This feature adds a local Windows hardware monitor to SmallTV-Ultra. The Windows agent reads CPU, GPU, RAM, and battery data, the Docker companion relays the latest verified snapshot, and the ESP8266 displays it through the `PC Hardware Monitor` theme.

## Runtime layout

```text
Windows hardware_agent.py :8787
        ↓ local HTTP + optional token
Docker smalltv-collector
        ↓ Wi-Fi HTTP POST /api/pc-metrics
SmallTV-Ultra ESP8266
```

The sensor agent is intentionally outside Docker because the hardened Linux container cannot directly read Windows hardware sensors.

## Install the Windows agent

From PowerShell:

```powershell
cd smalltv-dashboard
py -m pip install -r companion/requirements-windows.txt
py companion/hardware_agent.py --host 127.0.0.1 --port 8787 --token <same-token-as-.env>
```

For UI and transport testing without hardware sensors:

```powershell
py companion/hardware_agent.py --mock --port 8787 --token test-token
```

The first real run may require LibreHardwareMonitor/WMI access and administrator permission. A missing or inaccessible sensor is returned as `null`; it is never replaced with a guessed value.

## Configure Docker

Set these values in `.env`:

```text
SMALLTV_HARDWARE_URL=http://host.docker.internal:8787
SMALLTV_HARDWARE_TOKEN=<same-token-used-by-the-agent>
SMALLTV_HARDWARE_REFRESH_SEC=2
SMALLTV_HARDWARE_FRESHNESS_TIMEOUT_SEC=10
```

Start the existing collector normally:

```powershell
docker compose up -d --build
```

The collector keeps the existing AI-token bridge and posts hardware data separately to the device at `/api/pc-metrics`.

## Local API

The agent exposes:

- `GET /api/v1/health`
- `GET /api/v1/metrics`
- `GET /api/v1/device`
- `GET /api/v1/capabilities`

Use the `X-SmallTV-Hardware-Token` header when a token is configured.

Example:

```powershell
Invoke-RestMethod `
  -Uri http://127.0.0.1:8787/api/v1/metrics `
  -Headers @{ "X-SmallTV-Hardware-Token" = $env:SMALLTV_HARDWARE_TOKEN }
```

## Device behavior

The firmware accepts:

- `GET /api/pc-metrics`
- `POST /api/pc-metrics`

The device stores only the newest snapshot in RAM. It does not write sensor history to LittleFS. When data is unavailable or stale, the screen displays `N/A`, `OFFLINE`, or `RUN WINDOWS AGENT` rather than showing old values as live.

Select `PC Hardware Monitor` from the existing Display theme controls. Existing themes and AI telemetry remain separate.

## Troubleshooting

- `N/A` temperature: LibreHardwareMonitor did not expose that sensor, the sensor name is unsupported, or permission is insufficient.
- Agent health works but Docker cannot read metrics: check `SMALLTV_HARDWARE_URL`, `host.docker.internal`, and the token header.
- Device stays offline: verify the SmallTV IP and confirm the firmware includes `/api/pc-metrics`.
- Laptop sleep/shutdown: the relay stops receiving fresh timestamps and the device clears live status after the freshness timeout.
- Dedicated GPU absent: GPU fields remain `null`; CPU, RAM, and battery continue independently.

## Verification

```powershell
python -m unittest discover -s companion -p 'test_*.py' -v
npm test
py -m platformio run -d firmware
```

Do not flash the physical device until the compiled binary has passed validation and the user has explicitly approved the flash.
