You can turn your **GeekMagic SmallTV Ultra (ESP32)** into a dedicated real-time hardware monitoring display for your Lenovo laptop.

Since you already have the repository open, you can use the following prompt directly in Codex, Claude Code or Antigravity. The agent should inspect the existing firmware before making any architectural changes.

## **1. Proposed system architecture**

Proposed architecture — illustrative sensor readings

The laptop collects hardware information, exposes it through a lightweight local API, and the ESP device retrieves and displays the information over Wi-Fi. No cloud server or internet connection should be required after setup.

## **2. Display design concepts**

**Dashboard mode**

All important metrics at a glance.

**Temperature mode**

Large temperature gauge.

**Live graph mode**

Real-time temperature history.

**Clock + system mode**

Desktop clock with hardware information.

## **3. Recommended technology stack**

| Layer                      | Technology                            |
| -------------------------- | ------------------------------------- |
| Hardware sensor collection | LibreHardwareMonitor                  |
| Windows companion service  | C# / .NET                             |
| Local API                  | ASP.NET Core Minimal API              |
| Communication              | HTTP REST + JSON                      |
| ESP firmware               | Existing repository stack             |
| Display rendering          | Existing TFT/LVGL library             |
| Configuration              | Local web interface                   |
| Windows startup            | Task Scheduler or startup application |
| Storage                    | ESP persistent configuration          |
| Refresh interval           | Configurable, default 2 seconds       |

I would use C# rather than Node.js for the hardware monitoring service because LibreHardwareMonitor provides native .NET integration and more detailed hardware sensor access.

## **4. Complete copy-paste prompt**

# ESP32 SmallTV — Real-Time PC Hardware Monitoring System

## Project objective

Extend my existing GeekMagic SmallTV Ultra firmware repository to support real-time hardware monitoring of my Lenovo Windows 11 laptop.

The ESP device should function as a standalone external hardware monitoring display, retrieving system information from a lightweight Windows companion application over the local Wi-Fi network.

The system must work locally without requiring cloud services, paid APIs, external databases, or an internet connection.

## Phase 1: Analyze the existing repository

Before writing or modifying any code, thoroughly inspect the existing repository.

Identify:

- ESP chipset and hardware specifications.
- Display resolution, orientation and display driver.
- Available RAM, flash memory and filesystem.
- Firmware architecture and folder structure.
- Existing display rendering libraries.
- Existing Wi-Fi connection implementation.
- Existing HTTP client and server functionality.
- Existing configuration management.
- Available physical buttons or touch controls.
- Existing screens and navigation logic.
- Firmware compilation, flashing and OTA update process.
- Available system resources.

Determine whether the proposed functionality can be implemented within the existing hardware limitations.

Do not assume the exact ESP chipset, display resolution or framework. Verify them from the repository.

Reuse the existing architecture and libraries wherever possible. Do not rewrite the entire firmware or remove existing features.

## Phase 2: Windows companion application

Create a lightweight Windows companion application using C# and a compatible .NET version.

Use LibreHardwareMonitor as the primary hardware sensor provider.

The application should collect the following metrics where supported by the hardware.

### CPU

- CPU name
- Overall CPU utilization
- Individual core utilization
- CPU package temperature
- Maximum core temperature
- CPU clock speed
- CPU package power

### GPU

- GPU name
- GPU utilization
- GPU temperature
- GPU memory utilization
- GPU clock speed
- GPU power consumption

Support integrated and dedicated GPUs. Handle devices with multiple GPUs.

### Memory

- Total RAM
- Used RAM
- Available RAM
- RAM utilization percentage

### Storage

- Storage device name
- Storage temperature
- Total storage capacity
- Used storage capacity
- Read and write activity, where available

### Battery and system

- Battery percentage
- Charging status
- AC power connection
- Fan speed, where available
- System uptime
- Hostname
- Network upload speed
- Network download speed

Never return fabricated sensor readings.

If a sensor is unavailable, return null and expose an availability status. The ESP display should show N/A for unavailable values.

Handle sensors that require elevated privileges gracefully.

## Phase 3: Local monitoring API

Create a lightweight ASP.NET Core Minimal API inside the companion application.

Default port: 8787.

Allow the ESP device to communicate with the API over the local network.

Implement:

- GET /api/v1/health
- GET /api/v1/metrics
- GET /api/v1/device
- GET /api/v1/capabilities

The health endpoint should return the application's availability and version.

The metrics endpoint should return the latest cached hardware sensor readings.

The device endpoint should provide basic system information.

The capabilities endpoint should identify which sensors are supported and available.

### Example metrics response

```
{
  "version": 1,
  "hostname": "Lenovo-PC",
  "timestamp": 1795583400,
  "cpu": {
    "name": "CPU model",
    "temperature": 54.2,
    "usage": 24.5,
    "clockMHz": 3800,
    "powerWatts": 18.5
  },
  "gpu": {
    "name": "GPU model",
    "temperature": 48.3,
    "usage": 12.4,
    "memoryUsage": 28.5
  },
  "memory": {
    "totalGB": 16,
    "usedGB": 9.9,
    "usage": 61.9
  },
  "storage": {
    "temperature": 39.2,
    "usage": 48.5
  },
  "battery": {
    "percentage": 85,
    "charging": true
  },
  "network": {
    "downloadBytesPerSecond": 150000,
    "uploadBytesPerSecond": 24000
  },
  "fan": {
    "rpm": null
  },
  "uptimeSeconds": 14400
}
```

These values are illustrative examples only.

Keep the default response compact to reduce ESP memory usage. Extended sensor information can be exposed through optional endpoints.

Collect sensor data independently from HTTP requests. Cache the latest sensor readings so repeated API calls do not trigger unnecessary hardware polling.

## Phase 4: ESP firmware integration

Add a new PC Monitor mode to the existing firmware.

The ESP device should:

- Connect to the existing configured Wi-Fi network.
- Connect to the Windows companion application's local API.
- Retrieve hardware metrics every two seconds by default.
- Parse JSON responses safely.
- Update display values without noticeable flickering.
- Avoid blocking the main firmware loop.
- Handle HTTP errors and connection timeouts.
- Automatically reconnect when the laptop becomes available.
- Maintain existing clock, weather and other firmware features.

Use bounded memory allocations and appropriately sized JSON buffers.

Do not introduce unnecessary dependencies or large runtime overhead.

## Phase 5: Display screens

Implement multiple display modes adapted to the actual screen resolution.

### Screen 1: System dashboard

Display a compact 2×2 grid containing:

- CPU temperature and utilization
- GPU temperature and utilization
- RAM usage
- SSD temperature

Include connection status and the connected computer name.

### Screen 2: CPU details

Display:

- Large CPU temperature gauge
- CPU utilization
- Clock speed
- Power consumption, if available
- Maximum recorded temperature

### Screen 3: GPU details

Display:

- Large GPU temperature gauge
- GPU utilization
- GPU memory usage
- GPU clock speed, if available

### Screen 4: Memory and storage

Display:

- RAM utilization progress bar
- Used and total RAM
- SSD utilization
- SSD temperature

### Screen 5: Live performance graphs

Display rolling line graphs for:

- CPU temperature
- GPU temperature
- CPU utilization

Maintain a small fixed-size circular buffer for historical data.

Default history: 60 seconds.

Do not use unbounded arrays or write historical readings continuously to flash storage.

### Screen 6: Clock and hardware monitor

Display:

- Current time
- Current date
- CPU temperature
- GPU temperature
- RAM usage
- Battery percentage

Reuse the existing time synchronization functionality.

### Screen 7: Network monitor

Display:

- Download speed
- Upload speed
- Wi-Fi connection status
- Connection latency to the companion application, if implemented

## Phase 6: UI design system

Use a minimal, modern, dark hardware monitoring dashboard.

Design direction:

- Background: #0C111B
- Card background: #182130
- Primary text: #F8FAFC
- Secondary text: #94A3B8
- CPU accent: #4ADE80
- GPU accent: #38BDF8
- RAM accent: #C084FC
- Storage accent: #FBBF24
- Critical alert: #EF4444

Use:

- Large, readable temperature values.
- Compact progress bars.
- Minimal icons.
- Clear typography.
- Circular gauges where performance permits.
- Consistent spacing.
- High contrast.
- Lightweight graphical elements.

Avoid complex animations, excessive gradients and effects that increase rendering overhead.

Use partial screen updates wherever supported by the existing display library.

### Temperature indicators

Implement configurable temperature warning thresholds.

Example initial CPU thresholds:

- Below 60°C: green
- 60–74°C: yellow
- 75–89°C: orange
- 90°C and above: red

These are visual defaults, not universal hardware safety limits. GPU and storage thresholds should be independently configurable.

## Phase 7: Device configuration

Extend the existing ESP configuration interface, preferably its existing web administration page.

Add a PC Monitor settings section containing:

- Enable or disable PC Monitor mode.
- Companion application IP address or hostname.
- API port.
- Optional authentication token.
- Data refresh interval.
- Default display screen.
- Enabled screens.
- Automatic screen rotation.
- Screen rotation interval.
- Temperature warning thresholds.
- Display brightness.
- Offline display behavior.

Persist configuration using the repository's existing settings mechanism.

Do not erase existing Wi-Fi credentials or user settings during firmware updates.

## Phase 8: Connection and offline handling

Implement connection states:

- Connecting
- Connected
- Reconnecting
- Offline
- Authentication failed

When the laptop is shut down, asleep or disconnected:

- Stop displaying outdated readings as live data.
- Show an offline indicator.
- Optionally switch to the existing clock screen.
- Automatically retry using a bounded backoff strategy.
- Restore monitoring when the laptop becomes available.

Display unavailable individual sensors as N/A.

Track the timestamp of the last successful response and mark readings as stale when appropriate.

## Phase 9: Windows companion interface

Create a lightweight system tray application if practical.

The application should provide:

- Start and stop monitoring.
- Current local IP address.
- API port.
- API connection status.
- Hardware sensor availability.
- Live hardware readings.
- Start automatically with Windows option.
- Minimize to system tray.
- Connected ESP configuration instructions.

The application should not require a permanently open terminal.

Avoid Electron or other unnecessarily heavy desktop frameworks.

Use a native .NET desktop interface when needed.

## Phase 10: Security

The monitoring system is intended for trusted local networks.

Implement:

- Configurable API authentication token.
- Optional restriction to the ESP device's IP address.
- Read-only metrics endpoints.
- Request rate limiting.
- Input validation.
- Configurable network binding.
- Windows Firewall configuration limited to the necessary private network.
- No external telemetry.
- No cloud dependency.

Do not expose the API publicly or configure router port forwarding.

Clearly document that unencrypted local HTTP is intended only for trusted networks.

## Phase 11: Performance optimization

The Windows application must remain lightweight and suitable for continuous background execution.

The ESP firmware must remain responsive while monitoring.

Requirements:

- Cache sensor readings.
- Avoid excessive polling.
- Avoid blocking delays.
- Use fixed-size historical buffers.
- Prevent memory leaks.
- Avoid unnecessary JSON properties.
- Minimize full-screen redraws.
- Avoid unnecessary flash writes.
- Preserve watchdog stability.
- Recover from malformed or incomplete API responses.

Measure actual CPU usage, memory usage, firmware size and display refresh performance instead of claiming unverified performance improvements.

## Phase 12: Testing

Test the following scenarios:

- Normal laptop connection.
- Laptop shutdown.
- Laptop sleep and resume.
- Wi-Fi disconnection.
- API timeout.
- Invalid JSON response.
- Authentication failure.
- Unsupported temperature sensors.
- Missing dedicated GPU.
- Laptop IP address change.
- Extended continuous execution.
- ESP restart.
- Windows restart.
- Switching between existing firmware screens and PC monitoring screens.

Provide a mock API or simulation mode so that the display can be tested without requiring access to real hardware sensors.

## Phase 13: Deliverables

Provide:

1. Updated ESP firmware source code.
2. Windows companion application source code.
3. Local API documentation.
4. Configuration instructions.
5. Firmware build and flashing instructions.
6. Windows installation and startup instructions.
7. Troubleshooting guide.
8. Architecture documentation.
9. Mock hardware monitoring dataset.
10. Testing and verification report.

Suggested documentation structure:

```
docs/
  architecture.md
  api-reference.md
  windows-setup.md
  esp-setup.md
  troubleshooting.md
  testing.md
```

Keep the Windows companion application in a separate directory inside the repository, if appropriate.

## Implementation order

First, analyze the repository and explain the existing architecture.

Then identify hardware limitations and provide an implementation plan.

Implement in the following order:

1. Windows hardware sensor collection.
2. Local monitoring API.
3. Mock API and sample data.
4. ESP network integration.
5. Basic system dashboard.
6. Configuration and connection handling.
7. Additional display screens.
8. Windows system tray interface.
9. Security and performance optimization.
10. Testing and documentation.

Do not implement all advanced features before verifying the basic end-to-end data flow.

Do not flash the physical device or modify critical firmware settings automatically without approval.

Preserve all existing firmware functionality and follow the repository's existing coding conventions.

The final product should function as a polished, lightweight, standalone PC hardware monitoring display.

## **5. Future feature possibilities**

Once the basic hardware monitoring works, you could extend the device into a complete desktop companion.

| Feature                    | Purpose                                          |
| -------------------------- | ------------------------------------------------ |
| Hardware monitoring        | CPU, GPU, RAM, SSD                               |
| Battery monitoring         | Charging and battery status                      |
| Network monitoring         | Live upload and download speed                   |
| Docker monitoring          | Running container status                         |
| Development server monitor | Localhost service availability                   |
| GitHub dashboard           | Repository and PR information                    |
| Ollama monitor             | Running models and resource usage                |
| AI usage tracker           | API usage and token consumption where accessible |
| Prayer times               | Daily prayer schedule                            |
| Weather and clock          | Everyday desktop utility                         |

Given your local AI and software development workflow, the Docker, development server and Ollama monitoring modes could be particularly useful later.

**For the first MVP, focus exclusively on four metrics: CPU temperature, CPU utilization, GPU temperature and RAM usage.** Once the communication between Windows and the ESP is stable, expand the functionality.

I haven't inspected your currently open repository, so the prompt deliberately instructs the coding agent to verify the hardware specifications, firmware framework and available resources before implementation.
