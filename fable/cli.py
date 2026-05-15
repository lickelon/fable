import argparse
import os
import sys
from pathlib import Path

from fable.compiler import CompilerError, build_source, emit_ir, emit_log, emit_python, run_source
from fable.ir.validator import ValidationError
from fable.parser.llm_parser import LlmParser, LlmParserError
from fable.setup import doctor, setup_environment


def main(argv=None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    if args.command is None:
        parser.print_help()
        return 0
    try:
        source_parser = _make_source_parser(args)
        if args.command == "setup":
            result = setup_environment(
                model=args.model,
                model_path=args.model_path,
                install_deps=args.install_deps,
                skip_download=args.skip_download,
            )
            for message in result.messages:
                print(message)
            return 0
        if args.command == "doctor":
            result = doctor()
            for line in result.lines:
                print(line)
            return 0 if result.ok else 1
        if args.command == "emit-ir":
            _write_or_print(emit_ir(args.source, args.output, source_parser), args.output)
            return 0
        if args.command == "emit-python":
            _write_or_print(emit_python(args.source, args.output, source_parser), args.output)
            return 0
        if args.command == "emit-log":
            _write_or_print(emit_log(args.source, args.output, source_parser), args.output)
            return 0
        if args.command == "build":
            result = build_source(args.source, output_path=args.output, target=args.target, parser=source_parser)
            print(str(result.python_path))
            return 0
        if args.command == "run":
            result = run_source(args.source, parser=source_parser, output_path=args.output)
            return result.returncode
        parser.print_help()
        return 1
    except (CompilerError, LlmParserError, RuntimeError, ValidationError, ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="fable")
    subparsers = parser.add_subparsers(dest="command")

    setup_parser = subparsers.add_parser("setup")
    setup_parser.add_argument("--model")
    setup_parser.add_argument("--model-path", type=Path)
    setup_parser.add_argument("--install-deps", action="store_true")
    setup_parser.add_argument("--skip-download", action="store_true")

    subparsers.add_parser("doctor")

    emit_ir_parser = subparsers.add_parser("emit-ir")
    emit_ir_parser.add_argument("source", type=Path)
    emit_ir_parser.add_argument("-o", "--output", type=Path)
    _add_parser_options(emit_ir_parser)

    emit_python_parser = subparsers.add_parser("emit-python")
    emit_python_parser.add_argument("source", type=Path)
    emit_python_parser.add_argument("-o", "--output", type=Path)
    _add_parser_options(emit_python_parser)

    emit_log_parser = subparsers.add_parser("emit-log")
    emit_log_parser.add_argument("source", type=Path)
    emit_log_parser.add_argument("-o", "--output", type=Path)
    _add_parser_options(emit_log_parser)

    build_parser = subparsers.add_parser("build")
    build_parser.add_argument("source", type=Path)
    build_parser.add_argument("-o", "--output", type=Path)
    build_parser.add_argument("--target", choices=("python", "native"), default="python")
    _add_parser_options(build_parser)

    run_parser = subparsers.add_parser("run")
    run_parser.add_argument("source", type=Path)
    run_parser.add_argument("-o", "--output", type=Path)
    _add_parser_options(run_parser)

    return parser


def _add_parser_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--provider", choices=("transformers", "ollama"), default=os.environ.get("FABLE_PROVIDER", "transformers"))
    parser.add_argument("--model")
    parser.add_argument("--model-path")
    parser.add_argument("--endpoint")
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument("--seed", type=int)
    parser.add_argument("--max-new-tokens", type=int, default=512)
    parser.add_argument("--threads", type=int)
    parser.add_argument("--allow-download", action="store_true")


def _make_source_parser(args):
    if not hasattr(args, "provider"):
        return None
    return LlmParser(
        model=args.model_path or args.model,
        provider=args.provider,
        endpoint=args.endpoint,
        temperature=args.temperature,
        seed=args.seed,
        max_new_tokens=args.max_new_tokens,
        threads=args.threads,
        local_files_only=not args.allow_download,
    )


def _write_or_print(content: str, output_path) -> None:
    if output_path is None:
        print(content, end="")


if __name__ == "__main__":
    raise SystemExit(main())
