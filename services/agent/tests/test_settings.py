from __future__ import annotations

import unittest
from unittest.mock import patch

from flipradar_agent.bootstrap.settings import load_agent_settings


class AgentSettingsTests(unittest.TestCase):
    def test_sqlite_persistence_defaults_to_db_path_presence(self) -> None:
        with patch.dict(
            "os.environ",
            {
                "FLIPRADAR_ENABLE_SQLITE_PERSISTENCE": "",
                "FLIPRADAR_AGENT_DB_PATH": "~/.flipradar/agent.db",
            },
            clear=False,
        ):
            settings = load_agent_settings()

        self.assertTrue(settings.sqlite_persistence_enabled)

    def test_explicit_sqlite_disable_overrides_db_path(self) -> None:
        with patch.dict(
            "os.environ",
            {
                "FLIPRADAR_ENABLE_SQLITE_PERSISTENCE": "0",
                "FLIPRADAR_AGENT_DB_PATH": "~/.flipradar/agent.db",
            },
            clear=False,
        ):
            settings = load_agent_settings()

        self.assertFalse(settings.sqlite_persistence_enabled)

    def test_provider_and_timeout_values_are_bounded(self) -> None:
        with patch.dict(
            "os.environ",
            {
                "FLIPRADAR_RECOGNITION_PROVIDER": "serper-lens",
                "FLIPRADAR_ACTIVE_PRICE_PROVIDER": "serper-shopping",
                "FLIPRADAR_APIFY_SOLD_TIMEOUT_SECONDS": "999",
                "FLIPRADAR_VERIFIER_DIRECT_CONFIRM_THRESHOLD": "-1",
                "FLIPRADAR_OPENAI_VERIFIER_TIMEOUT_SECONDS": "999",
            },
            clear=False,
        ):
            settings = load_agent_settings()

        self.assertEqual(settings.recognition_provider, "serper-lens")
        self.assertEqual(settings.active_price_provider, "serper-shopping")
        self.assertEqual(settings.apify_sold_timeout_seconds, 120.0)
        self.assertEqual(settings.verifier_direct_confirm_threshold, 0.0)
        self.assertEqual(settings.openai_verifier_timeout_seconds, 30.0)

    def test_identity_timeout_can_be_disabled_for_dataset_collection(self) -> None:
        with patch.dict(
            "os.environ",
            {
                "FLIPRADAR_OPENAI_IDENTITY_TIMEOUT_SECONDS": "none",
            },
            clear=False,
        ):
            settings = load_agent_settings()

        self.assertIsNone(settings.openai_identity_timeout_seconds)


if __name__ == "__main__":
    unittest.main()
