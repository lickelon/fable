import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, List, Optional

from fable.backend.python_generator import generate_python
from fable.ir.schema import Program
from fable.ir.validator import validate_program
from fable.parser.base import Parser
from fable.parser.llm_parser import LlmParser


@dataclass(frozen=True)
class BuildResult:
    python_path: Path
    log_path: Path
    logs: List[str]
    warnings: List[str]


@dataclass(frozen=True)
class RunResult:
    build: BuildResult
    returncode: int
    stdout: str
    stderr: str


class CompilerError(Exception):
    pass


ProgressReporter = Callable[[str], None]


def parse_source(source_path: Path, parser: Optional[Parser] = None) -> Program:
    result = parse_with_logs(source_path, parser)
    return result.ir


def parse_with_logs(source_path: Path, parser: Optional[Parser] = None, progress: Optional[ProgressReporter] = None):
    active_parser = parser or LlmParser()
    source_path = Path(source_path)
    _report(progress, f"소스 읽는 중: {source_path}")
    source = source_path.read_text(encoding="utf-8")
    _report(progress, "LLM 파싱 중")
    result = active_parser.parse(source)
    if any("invalid-ir" in warning or "normalized-invalid" in warning for warning in result.warnings):
        _report(progress, "IR 보정 완료")
    _report(progress, "IR 검증 중")
    validate_program(result.ir)
    return result


def emit_ir(source_path: Path, output_path: Optional[Path] = None, parser: Optional[Parser] = None) -> str:
    result = parse_with_logs(source_path, parser)
    content = result.ir.to_json()
    if output_path is not None:
        _write_text(output_path, content)
    return content


def emit_python(source_path: Path, output_path: Optional[Path] = None, parser: Optional[Parser] = None) -> str:
    result = parse_with_logs(source_path, parser)
    content = generate_python(result.ir)
    if output_path is not None:
        _write_text(output_path, content)
    return content


def emit_log(source_path: Path, output_path: Optional[Path] = None, parser: Optional[Parser] = None) -> str:
    result = parse_with_logs(source_path, parser)
    content = _log_content(result)
    if output_path is not None:
        _write_text(output_path, content)
    return content


def build_source(
    source_path: Path,
    output_path: Optional[Path] = None,
    target: str = "python",
    parser: Optional[Parser] = None,
    progress: Optional[ProgressReporter] = None,
) -> BuildResult:
    if target != "python":
        raise CompilerError("native target is not implemented yet")
    _report(progress, f"빌드 시작: {source_path}")
    result = parse_with_logs(source_path, parser, progress=progress)
    python_path = Path(output_path) if output_path is not None else Path("build") / f"{Path(source_path).stem}.py"
    log_path = python_path.with_suffix(".log")
    _report(progress, "Python 코드 생성 중")
    python_code = generate_python(result.ir)
    _report(progress, f"Python 파일 작성: {python_path}")
    _write_text(python_path, python_code)
    _report(progress, f"로그 파일 작성: {log_path}")
    _write_text(log_path, _log_content(result))
    _report(progress, f"빌드 완료: {python_path}")
    return BuildResult(python_path=python_path, log_path=log_path, logs=result.logs, warnings=result.warnings)


def build_ir(ir_path: Path, output_path: Optional[Path] = None) -> Path:
    ir_path = Path(ir_path)
    program = Program.from_json(ir_path.read_text(encoding="utf-8"))
    validate_program(program)
    python_path = Path(output_path) if output_path is not None else _default_ir_output_path(ir_path)
    _write_text(python_path, generate_python(program))
    return python_path


def run_source(
    source_path: Path,
    parser: Optional[Parser] = None,
    output_path: Optional[Path] = None,
    input_text: Optional[str] = None,
    capture_output: bool = False,
    progress: Optional[ProgressReporter] = None,
) -> RunResult:
    build = build_source(source_path, output_path=output_path, target="python", parser=parser, progress=progress)
    _report(progress, f"실행 시작: {build.python_path}")
    completed = subprocess.run(
        [sys.executable, str(build.python_path)],
        input=input_text,
        check=False,
        stdout=subprocess.PIPE if capture_output else None,
        stderr=subprocess.PIPE if capture_output else None,
        text=True,
    )
    if completed.returncode == 0:
        _report(progress, "실행 완료")
    else:
        _report(progress, f"실행 실패: exit code {completed.returncode}")
    return RunResult(
        build=build,
        returncode=completed.returncode,
        stdout=completed.stdout or "",
        stderr=completed.stderr or "",
    )


def _write_text(path: Path, content: str) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def _report(progress: Optional[ProgressReporter], message: str) -> None:
    if progress is not None:
        progress(message)


def _default_ir_output_path(ir_path: Path) -> Path:
    if ir_path.name == "ir.json" and ir_path.parent.name == "generated" and ir_path.parent.parent.name:
        return Path("build") / f"{ir_path.parent.parent.name}.py"
    if ir_path.name.endswith(".ir.json"):
        return Path("build") / f"{ir_path.name[:-len('.ir.json')]}.py"
    return Path("build") / f"{ir_path.stem}.py"


def _log_content(result) -> str:
    lines = [*result.logs, *[f"warning:{warning}" for warning in result.warnings]]
    return "\n".join(lines) + "\n"
