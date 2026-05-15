import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional

from fable.backend.c_generator import generate_c
from fable.ir.schema import Program
from fable.ir.validator import validate_program
from fable.parser.base import Parser
from fable.parser.llm_parser import LlmParser


@dataclass(frozen=True)
class CompileResult:
    executable_path: Path
    c_path: Path
    log_path: Path
    logs: List[str]
    warnings: List[str]


class CompilerError(Exception):
    pass


def parse_source(source_path: Path, parser: Optional[Parser] = None) -> Program:
    result = parse_with_logs(source_path, parser)
    return result.ir


def parse_with_logs(source_path: Path, parser: Optional[Parser] = None):
    active_parser = parser or LlmParser()
    source = Path(source_path).read_text(encoding="utf-8")
    result = active_parser.parse(source)
    validate_program(result.ir)
    return result


def emit_ir(source_path: Path, output_path: Optional[Path] = None, parser: Optional[Parser] = None) -> str:
    result = parse_with_logs(source_path, parser)
    content = result.ir.to_json()
    if output_path is not None:
        _write_text(output_path, content)
    return content


def emit_c(source_path: Path, output_path: Optional[Path] = None, parser: Optional[Parser] = None) -> str:
    result = parse_with_logs(source_path, parser)
    content = generate_c(result.ir)
    if output_path is not None:
        _write_text(output_path, content)
    return content


def emit_log(source_path: Path, output_path: Optional[Path] = None, parser: Optional[Parser] = None) -> str:
    result = parse_with_logs(source_path, parser)
    content = "\n".join(result.logs) + "\n"
    if output_path is not None:
        _write_text(output_path, content)
    return content


def compile_source(source_path: Path, output_path: Path, parser: Optional[Parser] = None) -> CompileResult:
    result = parse_with_logs(source_path, parser)
    executable_path = Path(output_path)
    c_path = executable_path.with_suffix(".c")
    log_path = executable_path.with_suffix(".log")
    _write_text(c_path, generate_c(result.ir))
    _write_text(log_path, "\n".join(result.logs) + "\n")
    compiler = _find_c_compiler()
    executable_path.parent.mkdir(parents=True, exist_ok=True)
    completed = subprocess.run(
        [compiler, str(c_path), "-o", str(executable_path)],
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    if completed.returncode != 0:
        raise CompilerError(completed.stderr.strip() or "C compiler failed")
    return CompileResult(
        executable_path=executable_path,
        c_path=c_path,
        log_path=log_path,
        logs=result.logs,
        warnings=result.warnings,
    )


def _find_c_compiler() -> str:
    for name in ("cc", "clang", "gcc"):
        path = shutil.which(name)
        if path:
            return path
    raise CompilerError("no C compiler found")


def _write_text(path: Path, content: str) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
