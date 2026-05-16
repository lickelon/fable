import unittest
import os
import tempfile
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from fable.config import save_config, FableConfig, default_model_dir
from fable.cli import main


ROOT = Path(__file__).resolve().parents[1]


class CliTest(unittest.TestCase):
    def test_no_args_prints_help(self):
        stdout = StringIO()
        with patch("sys.stdout", new=stdout):
            code = main([])

        self.assertEqual(code, 0)
        self.assertIn("usage: fable", stdout.getvalue())

    def test_help_command_prints_help(self):
        stdout = StringIO()
        with patch("sys.stdout", new=stdout):
            code = main(["help"])

        self.assertEqual(code, 0)
        self.assertIn("usage: fable", stdout.getvalue())

    def test_help_command_prints_subcommand_help(self):
        stdout = StringIO()
        with patch("sys.stdout", new=stdout):
            code = main(["help", "run"])

        self.assertEqual(code, 0)
        self.assertIn("usage: fable run", stdout.getvalue())

    def test_config_show_prints_saved_config(self):
        stdout = StringIO()
        with tempfile.TemporaryDirectory() as tmp:
            with patch.dict(os.environ, {"FABLE_HOME": tmp}, clear=False):
                save_config(
                    FableConfig(
                        home=default_model_dir().parent.parent,
                        provider="transformers",
                        model_size="default",
                        model="Qwen/Qwen2.5-Coder-1.5B-Instruct",
                        model_path=default_model_dir("default"),
                    )
                )
                with patch("sys.stdout", new=stdout):
                    code = main(["config", "--show"])

        self.assertEqual(code, 0)
        self.assertIn('"model_size": "default"', stdout.getvalue())

    def test_build_ir_generates_python_without_source_parser(self):
        stdout = StringIO()
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "countdown_bell.py"
            with patch("sys.stdout", new=stdout):
                code = main(
                    [
                        "build-ir",
                        str(ROOT / "examples/countdown_bell/generated/ir.json"),
                        "-o",
                        str(output),
                    ]
                )

            self.assertEqual(code, 0)
            self.assertEqual(stdout.getvalue(), f"{output}\n")
            self.assertTrue(output.exists())


if __name__ == "__main__":
    unittest.main()
