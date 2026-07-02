import unittest

from flipradar_agent import __version__
from flipradar_contracts import ScanRequest


class ImportTests(unittest.TestCase):
    def test_agent_and_generated_contracts_import(self) -> None:
        self.assertEqual(__version__, "0.1.0")
        request = ScanRequest(
            scan_id="550e8400-e29b-41d4-a716-446655440000",
            mode="manual",
            captured_at="2026-06-29T12:00:00Z",
            execution_mode="fixture",
        )
        self.assertEqual(request.mode, "manual")


if __name__ == "__main__":
    unittest.main()
