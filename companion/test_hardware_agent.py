import json
import threading
import time
import unittest
from http.client import HTTPConnection
from unittest import mock

import hardware_agent


class HardwareAgentTests(unittest.TestCase):
    def test_real_reader_is_callable_sensor_collection_and_mock_reader_is_deterministic(self):
        self.assertIs(hardware_agent.create_reader(False), hardware_agent.collect_metrics)
        self.assertEqual(hardware_agent.create_reader(True)()["cpuTemp"], 54.2)

    def test_slow_temperature_provider_does_not_block_os_metrics(self):
        with mock.patch.object(hardware_agent, "_read_lhm_sensors", side_effect=lambda: time.sleep(1)):
            started = time.monotonic()
            result = hardware_agent.read_lhm_sensors_with_timeout(0.05)
        self.assertLess(time.monotonic() - started, 0.5)
        self.assertEqual(result, {"cpu": {}, "gpu": {}})

    def test_normalize_metrics_preserves_supported_values_and_nulls_missing_values(self):
        result = hardware_agent.normalize_metrics(
            {"cpuTemp": 54.2, "cpuUsage": 24.5, "ramUsage": 61.9},
            timestamp=1700000000,
            hostname="Lenovo-PC",
        )

        self.assertEqual(result["timestamp"], 1700000000)
        self.assertEqual(result["hostname"], "Lenovo-PC")
        self.assertEqual(result["cpu"]["temperature"], 54.2)
        self.assertEqual(result["cpu"]["usage"], 24.5)
        self.assertIsNone(result["gpu"]["temperature"])
        self.assertIsNone(result["battery"]["percentage"])

    def test_health_and_metrics_endpoints_return_cached_sensor_data(self):
        server = hardware_agent.create_server(
            host="127.0.0.1",
            port=0,
            reader=lambda: {"cpuTemp": 52.0, "ramUsage": 40.0},
        )
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        port = server.server_address[1]
        try:
            connection = HTTPConnection("127.0.0.1", port, timeout=2)
            connection.request("GET", "/api/v1/health")
            health = json.loads(connection.getresponse().read())
            self.assertTrue(health["available"])

            connection.request("GET", "/api/v1/metrics")
            metrics = json.loads(connection.getresponse().read())
            self.assertEqual(metrics["cpu"]["temperature"], 52.0)
            self.assertEqual(metrics["memory"]["usage"], 40.0)
            self.assertIsNone(metrics["gpu"]["usage"])
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)


if __name__ == "__main__":
    unittest.main()
