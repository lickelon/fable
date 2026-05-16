import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from fable.backend.python_generator import generate_python
from fable.compiler import build_ir, build_source, emit_ir, emit_log, emit_python, run_source
from fable.ir.schema import Program
from fable.parser.llm_parser import LlmParser


ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"
MAGIC_SOURCE = EXAMPLES / "magic_box/input.fable"
HONEST_SOURCE = EXAMPLES / "honest_scale/input.fable"


def generated_path(reference_name, file_name):
    return EXAMPLES / reference_name / "generated" / file_name


class FakeClient:
    def __init__(self, response):
        self.response = response

    def generate(self, model, prompt, options=None):
        return self.response


def fake_parser(reference_name):
    return LlmParser(
        model="fake-model",
        client=FakeClient(generated_path(reference_name, "ir.json").read_text(encoding="utf-8")),
    )


class CompilerTest(unittest.TestCase):
    def test_emit_ir_matches_reference(self):
        expected = generated_path("magic_box", "ir.json").read_text(encoding="utf-8")

        self.assertEqual(emit_ir(MAGIC_SOURCE, parser=fake_parser("magic_box")), expected)

    def test_emit_python_matches_reference(self):
        expected = generated_path("magic_box", "program.py").read_text(encoding="utf-8")

        self.assertEqual(emit_python(MAGIC_SOURCE, parser=fake_parser("magic_box")), expected)

    def test_emit_log_matches_reference(self):
        expected = generated_path("magic_box", "log.txt").read_text(encoding="utf-8")

        self.assertEqual(emit_log(MAGIC_SOURCE, parser=fake_parser("magic_box")), expected)

    def test_build_python_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "magic_box.py"

            result = build_source(MAGIC_SOURCE, output_path=output, parser=fake_parser("magic_box"))

            self.assertEqual(result.python_path, output)
            self.assertEqual(output.read_text(encoding="utf-8"), generated_path("magic_box", "program.py").read_text(encoding="utf-8"))

    def test_build_reports_progress(self):
        events = []
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "magic_box.py"

            build_source(MAGIC_SOURCE, output_path=output, parser=fake_parser("magic_box"), progress=events.append)

        self.assertEqual(events[0], f"빌드 시작: {MAGIC_SOURCE}")
        self.assertIn("소스 읽는 중: " + str(MAGIC_SOURCE), events)
        self.assertIn("LLM 파싱 중", events)
        self.assertIn("IR 검증 중", events)
        self.assertIn("Python 코드 생성 중", events)
        self.assertIn("Python 파일 작성: " + str(output), events)
        self.assertIn("빌드 완료: " + str(output), events)

    def test_build_ir_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "countdown_bell.py"

            result = build_ir(generated_path("countdown_bell", "ir.json"), output_path=output)

            self.assertEqual(result, output)
            self.assertEqual(output.read_text(encoding="utf-8"), generated_path("countdown_bell", "program.py").read_text(encoding="utf-8"))

    def test_run_magic_box(self):
        expected = generated_path("magic_box", "output.txt").read_text(encoding="utf-8")
        events = []
        with tempfile.TemporaryDirectory() as tmp:
            result = run_source(
                MAGIC_SOURCE,
                parser=fake_parser("magic_box"),
                output_path=Path(tmp) / "magic_box.py",
                input_text="3\nhi\n",
                capture_output=True,
                progress=events.append,
            )

        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, expected)
        self.assertIn("실행 시작: " + str(result.build.python_path), events)
        self.assertEqual(events[-1], "실행 완료")

    def test_run_honest_scale(self):
        expected = generated_path("honest_scale", "output.txt").read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as tmp:
            result = run_source(
                HONEST_SOURCE,
                parser=fake_parser("honest_scale"),
                output_path=Path(tmp) / "honest_scale.py",
                input_text="3\n",
                capture_output=True,
            )

        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, expected)

    def test_reference_python_runs_directly(self):
        completed = subprocess.run(
            [sys.executable, str(generated_path("honest_scale", "program.py"))],
            input="3\n",
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )

        self.assertEqual(completed.returncode, 0)
        self.assertEqual(completed.stdout, generated_path("honest_scale", "output.txt").read_text(encoding="utf-8"))

    def test_generate_python_from_reference_ir(self):
        ir = Program.from_json(generated_path("magic_box", "ir.json").read_text(encoding="utf-8"))
        expected = generated_path("magic_box", "program.py").read_text(encoding="utf-8")

        self.assertEqual(generate_python(ir), expected)


if __name__ == "__main__":
    unittest.main()
