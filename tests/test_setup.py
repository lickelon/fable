import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fable.config import DEFAULT_MODEL_ID, DEFAULT_MODEL_SIZE, configure_interactive, default_model_dir, load_config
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

                self.assertEqual(data["model_size"], DEFAULT_MODEL_SIZE)
                self.assertEqual(data["model"], DEFAULT_MODEL_ID)
                self.assertEqual(data["model_path"], str(default_model_dir()))

    def test_setup_can_select_model_size(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.dict(os.environ, {"FABLE_HOME": tmp}, clear=False):
                setup_environment(model_size="tiny", skip_download=True)
                data = json.loads((Path(tmp) / "config.json").read_text(encoding="utf-8"))

                self.assertEqual(data["model_size"], "tiny")
                self.assertEqual(data["model"], "Qwen/Qwen2.5-Coder-0.5B-Instruct")
                self.assertEqual(data["model_path"], str(default_model_dir("tiny")))

    def test_interactive_config_selects_model_size(self):
        answers = iter(["", "stable", "", "", "", "", "4096", "2", "y"])

        with tempfile.TemporaryDirectory() as tmp:
            with patch.dict(os.environ, {"FABLE_HOME": tmp}, clear=False):
                configure_interactive(input_fn=lambda _: next(answers), output_fn=lambda _: None)
                config = load_config()

                self.assertEqual(config.provider, "transformers")
                self.assertEqual(config.model_size, "stable")
                self.assertEqual(config.model, "Qwen/Qwen2.5-Coder-3B-Instruct")
                self.assertEqual(config.model_path, default_model_dir("stable"))
                self.assertEqual(config.max_new_tokens, 4096)
                self.assertEqual(config.threads, 2)
                self.assertTrue(config.allow_download)

    def test_legacy_model_size_aliases_load(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.dict(os.environ, {"FABLE_HOME": tmp}, clear=False):
                path = Path(tmp) / "config.json"
                path.write_text(
                    json.dumps(
                        {
                            "provider": "transformers",
                            "model_size": "1.5b",
                            "model": "Qwen/Qwen2.5-Coder-1.5B-Instruct",
                            "model_path": str(default_model_dir("1.5b")),
                        }
                    ),
                    encoding="utf-8",
                )

                config = load_config()

                self.assertEqual(config.model_size, "default")


if __name__ == "__main__":
    unittest.main()
