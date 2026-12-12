"""Test the workshop's bounded firmware handshake retry without motor hardware."""
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch

source = Path(__file__).resolve().parents[1] / "public/workshops/so101/so101.py"
spec = importlib.util.spec_from_file_location("so101", source)
so101 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(so101)


class FirmwareRetry(unittest.TestCase):
    def make_bus(self, failures):
        class Bus:
            port = "COM3"

            def __init__(self):
                self.calls = 0

            def sync_read(self, data_name, *args, **kwargs):
                self.calls += 1
                if self.calls <= failures:
                    raise ConnectionError("motor 5: Parsing error")
                return {"wrist_roll": 1}

        so101.retry_firmware_reads(Bus)
        return Bus()

    @patch.object(so101.time, "sleep")
    def test_transient_error_recovers(self, sleep):
        bus = self.make_bus(2)
        self.assertEqual(bus.sync_read("Firmware_Major_Version", normalize=False), {"wrist_roll": 1})
        self.assertEqual(bus.calls, 3)
        self.assertEqual(sleep.call_count, 2)

    @patch.object(so101.time, "sleep")
    def test_persistent_error_fails_closed(self, sleep):
        bus = self.make_bus(3)
        with self.assertRaises(ConnectionError):
            bus.sync_read("Firmware_Minor_Version")
        self.assertEqual(bus.calls, 3)

    @patch.object(so101.time, "sleep")
    def test_other_reads_not_retried(self, sleep):
        bus = self.make_bus(1)
        with self.assertRaises(ConnectionError):
            bus.sync_read("Present_Position")
        self.assertEqual(bus.calls, 1)
        sleep.assert_not_called()


if __name__ == "__main__":
    unittest.main()
