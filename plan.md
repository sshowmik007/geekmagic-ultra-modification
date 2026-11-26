# SmallTV PC Hardware Monitor Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a local real-time PC hardware monitor for CPU, GPU, RAM, battery, and connection state while preserving every existing SmallTV theme and AI telemetry feature.

**Architecture:** A native Windows Python sensor agent reads Windows hardware data and exposes a small authenticated local API. The existing Docker Python companion polls that API, caches the latest verified observation, and forwards a compact payload to the existing ESP8266 firmware over the local Wi-Fi network. The ESP8266 stores only the latest bounded snapshot and renders one new PC Monitor theme; the dashboard configures and previews that theme through the existing settings system.

**Tech Stack:** Python 3.12, `psutil` for OS metrics, LibreHardwareMonitor through its Windows WMI interface for hardware sensors, existing Docker Compose/Python companion, ESP8266 Arduino firmware, ArduinoJson, existing Tailwind/vanilla JavaScript dashboard, Node test runner, Python `unittest`.

**Spec:** User-provided PC hardware monitoring proposal in `C:\Users\SadmanShowmik\.codex\attachments\f0930efc-6bd8-4b45-92e7-f8ede06c3717\Pasted text.txt`

## Global Constraints

- Keep the current hardware target: ESP8266EX, 240×240 ST7789, 4 MB flash; do not convert the firmware to ESP32.
- Keep all existing weather, prayer, clock, AI-token, photo, network, focus, notification, OTA, and Wi-Fi features working.
- Sensor collection runs natively on Windows; the hardened Linux Docker container does not access hardware registers directly.
- Use real observations only; unsupported or permission-denied sensors are `null` and render as `N/A`.
- Keep the device payload compact and bounded; do not persist historical sensor samples to flash.
- Default refresh interval is 2 seconds at the sensor agent and 10 seconds at the existing device relay until an end-to-end measurement proves a lower interval is safe.
- Bind the Windows sensor API to loopback by default and require the existing bridge token for relay access.
- Do not add a system-tray application, graphs, cloud service, database, or router port forwarding in the first implementation.
- Do not flash the physical device automatically.

## File Map

- Create `companion/hardware_agent.py`: Windows sensor collection, normalization, cached API, and mock mode.
- Create `companion/test_hardware_agent.py`: unit and local HTTP tests using deterministic fake sensor data.
- Create `companion/requirements-windows.txt`: native-agent dependencies separate from the Linux Docker image.
- Modify `companion/companion.py`: read the hardware API, apply freshness/offline rules, and push PC metrics.
- Modify `companion/test_companion.py`: test valid, unavailable, stale, and malformed hardware observations.
- Modify `docker-compose.yml`: add the host sensor API URL and hardware relay settings without weakening container hardening.
- Modify `.env.example` and `companion/setup_windows.ps1`: document and configure the host sensor URL/token.
- Modify `firmware/src/main.cpp`: add bounded PC metrics state, `/api/pc-metrics` handlers, and the PC Monitor renderer.
- Modify `src/state.js`: add PC metrics/default unavailable state and settings actions.
- Modify `src/main.js`: add PC Monitor controls, live values, stale/offline copy, and a 240×240 preview.
- Modify `server.js`: add test-mode PC metrics/settings behavior while preserving live device proxy behavior.
- Modify `test/server.test.js` and `test/state.test.js`: cover the dashboard contract and unavailable defaults.
- Modify `README.md` and add `docs/pc-hardware-monitor.md`: document installation, permissions, API contract, troubleshooting, and rollback.

## Data Contract

The Windows agent returns this compact JSON shape from `GET /api/v1/metrics`:

```json
{
  "version": 1,
  "timestamp": 1795583400,
  "hostname": "Lenovo-PC",
  "online": true,
  "cpu": { "name": "CPU model", "temperature": 54.2, "usage": 24.5 },
  "gpu": { "name": "GPU model", "temperature": 48.3, "usage": 12.4, "memoryUsage": 28.5 },
  "memory": { "totalGB": 16.0, "usedGB": 9.9, "usage": 61.9 },
  "battery": { "percentage": 85.0, "charging": true },
  "availability": { "cpuTemperature": true, "gpuTemperature": true, "battery": true }
}
```

Every unavailable numeric or boolean value is `null`; `online` describes the agent response, not whether every sensor exists.

The device payload uses the same nested names under `POST /api/pc-metrics`, plus `observedAt` and `telemetryState` with values `live`, `stale`, or `unavailable`.

## Implementation Tasks

### Task 1: Windows Sensor Agent Contract

**Files:**
- Create: `companion/hardware_agent.py`
- Create: `companion/test_hardware_agent.py`
- Create: `companion/requirements-windows.txt`

**Interfaces:**
- Produces `normalize_metrics(raw, timestamp=None, hostname=None) -> dict`.
- Produces `create_server(host, port, reader, token="") -> ThreadingHTTPServer`.
- Serves `GET /api/v1/health`, `/api/v1/metrics`, `/api/v1/device`, and `/api/v1/capabilities`.

- [ ] Write a failing test proving supported values survive normalization and missing CPU/GPU/battery values become `None`.
- [ ] Run `python -m unittest companion.test_hardware_agent -v`; confirm failure because `hardware_agent` does not exist.
- [ ] Write a failing test proving the health and metrics endpoints return the cached fake snapshot.
- [ ] Implement normalization, bounded cache, JSON response helper, and loopback HTTP server using only the Python standard library.
- [ ] Implement OS collection with `psutil`; return `None` when the module or metric is unavailable.
- [ ] Implement the LibreHardwareMonitor WMI adapter as an optional Windows path. Match sensors by type/name, never assume a sensor exists, and catch permission/WMI errors as unavailable data.
- [ ] Add `--mock`, `--host`, `--port`, `--interval`, and `--token` command-line options. Mock mode returns deterministic CPU/GPU/RAM/battery values for UI testing.
- [ ] Add `psutil` and the chosen WMI client package to `requirements-windows.txt`; do not add either to the Linux Docker image.
- [ ] Run the focused tests and confirm PASS.

### Task 2: Existing Companion Relay

**Files:**
- Modify: `companion/companion.py`
- Modify: `companion/test_companion.py`
- Modify: `docker-compose.yml`
- Modify: `.env.example`
- Modify: `companion/setup_windows.ps1`

**Interfaces:**
- Consumes `GET ${SMALLTV_HARDWARE_URL}/api/v1/metrics`.
- Produces a normalized `pcMetrics` object for the device push path.

- [ ] Write a failing test for a valid hardware response being normalized with `telemetryState="live"`.
- [ ] Write a failing test for malformed JSON, timeout, and stale timestamp becoming `telemetryState="unavailable"` without raising from the main loop.
- [ ] Implement `read_hardware_metrics(cfg)` with a short timeout and no fabricated fallback values.
- [ ] Add `hardware_refresh_sec`, `hardware_freshness_timeout_sec`, and `hardware_url` to config/environment parsing.
- [ ] Keep the existing `/provider-event` bridge and AI-token flow unchanged.
- [ ] Add a separate `pcMetrics` field to the outgoing device payload; do not overload `/api/tokens` semantics.
- [ ] Add `SMALLTV_HARDWARE_URL=http://host.docker.internal:8787` and a documented token variable to Compose.
- [ ] Keep `read_only`, non-root, dropped capabilities, and loopback bridge publication unchanged.
- [ ] Run all companion tests.

### Task 3: Firmware PC Metrics Contract

**Files:**
- Modify: `firmware/src/main.cpp`
- Modify: `test/server.test.js` if the mock contract is added in the same task.

**Interfaces:**
- Serves `GET /api/pc-metrics`.
- Accepts `POST /api/pc-metrics` with bounded JSON.
- Stores only the latest snapshot in RAM; does not write metrics to LittleFS.

- [ ] Write a failing contract test for valid metrics and `null` unavailable values.
- [ ] Add a fixed-size `PcMetrics` struct with CPU, GPU, RAM, battery, hostname, observed time, and state fields.
- [ ] Validate JSON types and clamp display percentages to `0..100`; reject malformed JSON with HTTP 400.
- [ ] Clear the previous snapshot when the relay sends `unavailable` so stale readings are not shown as live.
- [ ] Mark the snapshot stale after the configured freshness window in the existing loop.
- [ ] Register the two handlers beside the existing `/api/tokens` handlers.
- [ ] Run the firmware asset and Node contract tests; run PlatformIO when available.

### Task 4: PC Monitor Firmware Theme

**Files:**
- Modify: `firmware/src/main.cpp`

**Interfaces:**
- Adds one theme named `PC Hardware Monitor` to `allThemes` and `renderCurrentTheme()`.

- [ ] Write the renderer layout map before coding: header 12–228, CPU card 12–112, GPU card 128–228, RAM/battery footer, and offline badge.
- [ ] Render CPU temperature/utilization, GPU temperature/utilization, RAM percentage, battery percentage, hostname, and `N/A` for null values.
- [ ] Use existing ST7789 colors and fonts; do not add a graphics library or circular graph dependency.
- [ ] Update only the bounded dynamic regions after the first render to avoid full-screen flicker.
- [ ] Show `OFFLINE` or `STALE` when appropriate and never show old values as live.
- [ ] Add the theme to auto-rotation using existing `activeThemes` and `switchInterval` behavior.
- [ ] Validate the binary size and magic byte before any physical flashing.

### Task 5: Dashboard UI and State

**Files:**
- Modify: `src/state.js`
- Modify: `src/main.js`
- Modify: `server.js`
- Modify: `test/state.test.js`
- Modify: `test/server.test.js`

**Interfaces:**
- Dashboard state exposes `pcMetrics` with unavailable defaults.
- Dashboard can select `PC Hardware Monitor` through existing theme controls.
- Test server returns deterministic PC metrics only in test mode; live mode continues proxying the device.

- [ ] Write failing state tests for unavailable defaults, theme selection, and null sensor display values.
- [ ] Write failing server tests for `GET /api/pc-metrics` and the saved PC Monitor settings.
- [ ] Add the PC Monitor theme to the existing theme list and active-theme controls.
- [ ] Add a compact 240×240 preview matching the firmware layout.
- [ ] Add connection state, last update age, sensor availability, and `N/A` labels.
- [ ] Add only necessary settings: enabled, refresh interval, sensor URL/token, and default theme.
- [ ] Keep the existing AI telemetry UI separate from PC metrics.
- [ ] Run all Node tests.

### Task 6: Installation and Verification

**Files:**
- Create: `docs/pc-hardware-monitor.md`
- Modify: `README.md`
- Modify: `companion/setup_windows.ps1`

- [ ] Document installing Python dependencies and LibreHardwareMonitor/WMI requirements.
- [ ] Document starting the mock agent and checking all four API endpoints.
- [ ] Document starting the native agent and Docker relay separately.
- [ ] Document Windows Firewall scope and loopback/token behavior.
- [ ] Document unsupported sensors, administrator permission, laptop sleep, shutdown, Wi-Fi loss, malformed JSON, and IP changes.
- [ ] Add a verification checklist for CPU, GPU, RAM, battery, stale state, and ESP restart.
- [ ] Run `npm test`, `python -m unittest discover -s companion -p 'test_*.py' -v`, and the Windows mock-agent smoke test.
- [ ] Run `py -m platformio run -d firmware` when PlatformIO is installed; otherwise record compilation as unverified.
- [ ] Do not flash hardware until the user explicitly approves the validated binary.

## Explicitly Deferred

- Live graphs and 60-second history.
- Multiple PC-monitor screens.
- System-tray GUI.
- Fan control, power control, Docker monitoring, Ollama monitoring, and cloud integrations.
- Automatic startup registration before the command-line agent is stable.
- ESP32 migration.

## Completion Criteria

- A real Windows agent returns verified CPU/GPU/RAM/battery values or explicit `null` values.
- Docker can relay those values without exposing the sensor API publicly.
- The ESP8266 displays the latest values and clearly identifies live, stale, offline, and unavailable states.
- The dashboard previews and configures the same screen.
- Existing tests pass, new tests cover the failure cases, and the firmware binary passes size/magic-byte validation.
