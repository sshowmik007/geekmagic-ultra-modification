#!/usr/bin/env python3
"""Local Windows hardware metrics agent for the SmallTV PC Monitor theme."""

import argparse
import json
import os
import platform
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def _number(value):
    try:
        return float(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def _value(raw, *keys):
    for key in keys:
        if key in raw:
            return raw[key]
    return None


def normalize_metrics(raw, timestamp=None, hostname=None):
    raw = raw if isinstance(raw, dict) else {}
    cpu = raw.get("cpu") if isinstance(raw.get("cpu"), dict) else {}
    gpu = raw.get("gpu") if isinstance(raw.get("gpu"), dict) else {}
    memory = raw.get("memory") if isinstance(raw.get("memory"), dict) else {}
    battery = raw.get("battery") if isinstance(raw.get("battery"), dict) else {}

    return {
        "version": 1,
        "timestamp": timestamp if timestamp is not None else int(time.time()),
        "hostname": hostname or raw.get("hostname") or platform.node() or None,
        "online": True,
        "cpu": {
            "name": cpu.get("name") or raw.get("cpuName"),
            "temperature": _number(cpu.get("temperature", _value(raw, "cpuTemp"))),
            "usage": _number(cpu.get("usage", _value(raw, "cpuUsage"))),
        },
        "gpu": {
            "name": gpu.get("name") or raw.get("gpuName"),
            "temperature": _number(gpu.get("temperature", _value(raw, "gpuTemp"))),
            "usage": _number(gpu.get("usage", _value(raw, "gpuUsage"))),
            "memoryUsage": _number(gpu.get("memoryUsage", _value(raw, "gpuMemoryUsage"))),
        },
        "memory": {
            "totalGB": _number(memory.get("totalGB", _value(raw, "ramTotalGB"))),
            "usedGB": _number(memory.get("usedGB", _value(raw, "ramUsedGB"))),
            "usage": _number(memory.get("usage", _value(raw, "ramUsage"))),
        },
        "battery": {
            "percentage": _number(battery.get("percentage", _value(raw, "batteryPct"))),
            "charging": battery.get("charging", raw.get("charging")),
        },
        "availability": {
            "cpuTemperature": _number(cpu.get("temperature", _value(raw, "cpuTemp"))) is not None,
            "gpuTemperature": _number(gpu.get("temperature", _value(raw, "gpuTemp"))) is not None,
            "battery": _number(battery.get("percentage", _value(raw, "batteryPct"))) is not None,
        },
    }


def _read_lhm_sensors():
    """Read optional LibreHardwareMonitor WMI sensors; missing access means no values."""
    try:
        import wmi

        connection = wmi.WMI(namespace=r"root\LibreHardwareMonitor")
        values = {"cpu": {}, "gpu": {}}
        for sensor in connection.Sensor():
            sensor_type = str(getattr(sensor, "SensorType", ""))
            name = str(getattr(sensor, "Name", ""))
            value = _number(getattr(sensor, "Value", None))
            if value is None:
                continue
            label = name.lower()
            if sensor_type == "Temperature":
                if "gpu" in label or "core" in label and "cpu" not in label:
                    values["gpu"].setdefault("temperature", value)
                elif any(term in label for term in ("cpu package", "cpu core", "tdie", "tctl")):
                    values["cpu"].setdefault("temperature", value)
            elif sensor_type == "Load":
                if "gpu" in label:
                    values["gpu"].setdefault("usage", value)
        return values
    except Exception:
        return {"cpu": {}, "gpu": {}}


def read_lhm_sensors_with_timeout(timeout=0.5):
    result = {"cpu": {}, "gpu": {}}

    def read():
        nonlocal result
        try:
            result = _read_lhm_sensors()
        except Exception:
            pass

    worker = threading.Thread(target=read, daemon=True)
    worker.start()
    worker.join(max(0.05, float(timeout)))
    # shortcut: WMI calls cannot be cancelled, return OS metrics while a stuck probe exits in the background.
    return result if not worker.is_alive() else {"cpu": {}, "gpu": {}}


def collect_metrics():
    raw = {}
    try:
        import psutil

        raw["cpuUsage"] = psutil.cpu_percent(interval=0.05)
        memory = psutil.virtual_memory()
        raw["ramTotalGB"] = memory.total / (1024 ** 3)
        raw["ramUsedGB"] = memory.used / (1024 ** 3)
        raw["ramUsage"] = memory.percent
        battery = psutil.sensors_battery()
        if battery is not None:
            raw["batteryPct"] = battery.percent
            raw["charging"] = battery.power_plugged
    except Exception:
        pass

    raw["cpuName"] = platform.processor() or None
    sensors = read_lhm_sensors_with_timeout()
    raw["cpu"] = {**sensors.get("cpu", {}), "name": raw["cpuName"]}
    raw["gpu"] = sensors.get("gpu", {})
    return normalize_metrics(raw)


def mock_metrics():
    return {"cpuTemp": 54.2, "cpuUsage": 24.5, "gpuTemp": 48.3, "gpuUsage": 12.4, "ramUsage": 61.9, "batteryPct": 85.0, "charging": True}


def create_reader(mock_mode=False):
    return mock_metrics if mock_mode else collect_metrics


class _MetricCache:
    def __init__(self, reader, interval):
        self.reader = reader
        self.interval = max(0.5, float(interval))
        self.value = normalize_metrics({})
        self.lock = threading.Lock()
        self.stop = threading.Event()
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def _run(self):
        while not self.stop.is_set():
            try:
                value = normalize_metrics(self.reader())
            except Exception:
                value = normalize_metrics({})
            with self.lock:
                self.value = value
            self.stop.wait(self.interval)

    def snapshot(self):
        with self.lock:
            return json.loads(json.dumps(self.value))


class _HardwareServer(ThreadingHTTPServer):
    allow_reuse_address = True

    def __init__(self, address, reader, token="", interval=2):
        self.cache = _MetricCache(reader, interval)
        self.token = token
        super().__init__(address, _HardwareHandler)

    def server_close(self):
        self.cache.stop.set()
        self.cache.thread.join(timeout=2)
        super().server_close()


class _HardwareHandler(BaseHTTPRequestHandler):
    def _authorized(self):
        if not self.server.token:
            return True
        supplied = self.headers.get("X-SmallTV-Hardware-Token", "")
        return supplied == self.server.token

    def _send_json(self, status, payload):
        body = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if not self._authorized():
            self._send_json(401, {"error": "Invalid hardware token"})
            return
        snapshot = self.server.cache.snapshot()
        if self.path == "/api/v1/health":
            self._send_json(200, {"available": True, "version": 1})
        elif self.path == "/api/v1/metrics":
            self._send_json(200, snapshot)
        elif self.path == "/api/v1/device":
            self._send_json(200, {"hostname": snapshot["hostname"], "platform": platform.platform()})
        elif self.path == "/api/v1/capabilities":
            self._send_json(200, {"version": 1, "sensors": snapshot["availability"]})
        else:
            self._send_json(404, {"error": "Not found"})

    def log_message(self, *_args):
        return


def create_server(host="127.0.0.1", port=8787, reader=collect_metrics, token="", interval=2):
    return _HardwareServer((host, int(port)), reader, token, interval)


def main():
    parser = argparse.ArgumentParser(description="SmallTV Windows hardware sensor agent")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8787)
    parser.add_argument("--interval", type=float, default=2)
    parser.add_argument("--token", default=os.getenv("SMALLTV_HARDWARE_TOKEN", ""))
    parser.add_argument("--mock", action="store_true")
    args = parser.parse_args()
    reader = create_reader(args.mock)
    server = create_server(args.host, args.port, reader, args.token, args.interval)
    print(f"SmallTV hardware agent listening on http://{args.host}:{args.port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
