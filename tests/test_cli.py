import os
import tempfile
import unittest
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from fable.config import save_config, FableConfig, default_model_dir
from fable.cli import main
from fable.parser.llm_parser import LlmParser


ROOT = Path(__file__).resolve().parents[1]


class FakeClient:
    def __init__(self, response):
        self.response = response

    def generate(self, model, prompt, options=None):
        return self.response


def fake_parser(reference_name):
    ir = (ROOT / "examples" / reference_name / "generated" / "ir.json").read_text(encoding="utf-8")
    return LlmParser(model="fake-model", client=FakeClient(ir))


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

    def test_build_prints_progress_to_stderr(self):
        stdout = StringIO()
        stderr = StringIO()
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "magic_box.py"
            with patch("fable.cli._make_source_parser", return_value=fake_parser("magic_box")):
                with patch("sys.stdout", new=stdout), patch("sys.stderr", new=stderr):
                    code = main(["build", str(ROOT / "examples/magic_box/input.fable"), "-o", str(output)])

        self.assertEqual(code, 0)
        self.assertEqual(stdout.getvalue(), f"{output}\n")
        self.assertIn("[fable] 빌드 시작:", stderr.getvalue())
        self.assertIn("[fable] LLM 파싱 중", stderr.getvalue())
        self.assertIn("[fable] 빌드 완료:", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
