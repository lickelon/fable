import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fable.config import default_model_dir, load_config
from fable.setup import doctor, setup_environment


class SetupTest(unittest.TestCase):
    def test_setup_writes_config_without_download(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.dict(os.environ, {"FABLE_HOME": tmp}, clear=False):
                result = setup_environment(model="local-model", skip_download=True)
                config_path = Path(tmp) / "config.json"

                self.assertEqual(result.config_path, config_path)
                self.assertTrue(config_path.exists())
                self.assertEqual(load_config().model, "local-model")
                self.assertIn("model download: skipped", result.messages)

    def test_doctor_reports_missing_model_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.dict(os.environ, {"FABLE_HOME": tmp}, clear=False):
                setup_environment(model="local-model", skip_download=True)

                result = doctor()

                self.assertFalse(result.ok)
                self.assertTrue(any("default model path: missing" in line for line in result.lines))

    def test_config_uses_default_model_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.dict(os.environ, {"FABLE_HOME": tmp}, clear=False):
                setup_environment(skip_download=True)
                data = json.loads((Path(tmp) / "config.json").read_text(encoding="utf-8"))

                self.assertEqual(data["model_path"], str(default_model_dir()))


if __name__ == "__main__":
    unittest.main()
