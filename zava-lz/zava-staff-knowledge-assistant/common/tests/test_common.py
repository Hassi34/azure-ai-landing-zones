"""Unit tests for common/ (no Azure access). Run: python -m unittest discover -s common/tests"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from ska_common import auth
from ska_common.settings import SettingsError, load_release_settings

FIXTURES = Path(__file__).resolve().parents[2] / "pipelines" / "tests" / "fixtures"


class AuthTests(unittest.TestCase):
    PIPELINE = {"SKA_TENANT_ID": "t", "SKA_CLIENT_ID": "c", "SKA_SERVICE_CONNECTION_ID": "s", "SYSTEM_ACCESSTOKEN": "a"}

    def test_pipeline_detection(self):
        self.assertTrue(auth.running_in_pipeline(self.PIPELINE))
        self.assertFalse(auth.running_in_pipeline({}))

    def test_pipeline_uses_azure_pipelines_credential(self):
        try:
            from azure.identity import AzurePipelinesCredential
        except ImportError:  # pragma: no cover
            self.skipTest("azure-identity not installed")
        self.assertIsInstance(auth.get_credential(self.PIPELINE), AzurePipelinesCredential)

    def test_half_configured_pipeline_fails_loudly(self):
        with self.assertRaisesRegex(RuntimeError, "SYSTEM_ACCESSTOKEN"):
            auth.get_credential({k: v for k, v in self.PIPELINE.items() if k != "SYSTEM_ACCESSTOKEN"})


class SettingsTests(unittest.TestCase):
    def test_reads_terraform_output_json(self):
        s = load_release_settings(FIXTURES / "infra-outputs-dev.json", "dev")
        self.assertEqual(s["model_prefix"], "ai-gateway/")

    def test_refuses_other_environment_and_missing_keys(self):
        with self.assertRaisesRegex(SettingsError, "not 'prod'"):
            load_release_settings(FIXTURES / "infra-outputs-dev.json", "prod")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "o.json"
            path.write_text(json.dumps({"release_settings": {"value": {"environment": "dev"}}}))
            with self.assertRaisesRegex(SettingsError, "search_endpoint"):
                load_release_settings(path)
            with self.assertRaisesRegex(SettingsError, "not found"):
                load_release_settings(Path(tmp) / "missing.json")


if __name__ == "__main__":
    unittest.main()
