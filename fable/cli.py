import argparse
import os
import sys
from pathlib import Path

from fable.compiler import CompilerError, build_ir, build_source, emit_ir, emit_log, emit_python, run_source
from fable.config import DEFAULT_MAX_NEW_TOKENS, MODEL_CHOICES, configure_interactive, format_config, is_model_dir, load_config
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
        if args.command == "help":
            return _print_help(parser, args.topic)
        if args.command == "config":
            if args.show:
                print(format_config(load_config()), end="")
            else:
                path = configure_interactive()
                print(f"config: {path}")
            return 0
        if args.command == "setup":
            result = setup_environment(
                model=args.model,
                model_size=args.model_size,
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
        if args.command == "build-ir":
            print(str(build_ir(args.ir, output_path=args.output)))
            return 0
        if args.command == "build":
            result = build_source(
                args.source,
                output_path=args.output,
                target=args.target,
                parser=source_parser,
                progress=_progress,
            )
            print(str(result.python_path))
            return 0
        if args.command == "run":
            result = run_source(args.source, parser=source_parser, output_path=args.output, progress=_progress)
            return result.returncode
        parser.print_help()
        return 1
    except (CompilerError, LlmParserError, RuntimeError, ValidationError, ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="fable")
    subparsers = parser.add_subparsers(dest="command")

    help_parser = subparsers.add_parser("help")
    help_parser.add_argument("topic", nargs="?")

    config_parser = subparsers.add_parser("config")
    config_parser.add_argument("--show", action="store_true")

    setup_parser = subparsers.add_parser("setup")
    setup_parser.add_argument("--model")
    setup_parser.add_argument("--model-size", choices=tuple(MODEL_CHOICES), default=None)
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

    build_ir_parser = subparsers.add_parser("build-ir")
    build_ir_parser.add_argument("ir", type=Path)
    build_ir_parser.add_argument("-o", "--output", type=Path)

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
    parser.add_argument("--provider", choices=("transformers", "ollama"))
    parser.add_argument("--model")
    parser.add_argument("--model-path")
    parser.add_argument("--endpoint")
    parser.add_argument("--temperature", type=float)
    parser.add_argument("--seed", type=int)
    parser.add_argument("--max-new-tokens", type=int)
    parser.add_argument("--threads", type=int)
    parser.add_argument("--allow-download", action=argparse.BooleanOptionalAction, default=None)


def _make_source_parser(args):
    if not hasattr(args, "provider"):
        return None
    config = load_config()
    model = args.model_path or args.model or os.environ.get("FABLE_MODEL") or _config_model(config)
    return LlmParser(
        model=model,
        provider=args.provider or os.environ.get("FABLE_PROVIDER") or config.provider,
        endpoint=args.endpoint or config.endpoint,
        temperature=args.temperature if args.temperature is not None else config.temperature,
        seed=args.seed,
        max_new_tokens=args.max_new_tokens if args.max_new_tokens is not None else config.max_new_tokens,
        threads=args.threads if args.threads is not None else config.threads,
        local_files_only=not (args.allow_download if args.allow_download is not None else config.allow_download),
    )


def _config_model(config):
    if config.model_path is not None and is_model_dir(config.model_path):
        return str(config.model_path)
    return config.model


def _print_help(parser: argparse.ArgumentParser, topic) -> int:
    if topic is None:
        parser.print_help()
        return 0
    try:
        parser.parse_args([topic, "--help"])
    except SystemExit as exc:
        return int(exc.code or 0)
    return 0


def _write_or_print(content: str, output_path) -> None:
    if output_path is None:
        print(content, end="")


def _progress(message: str) -> None:
    print(f"[fable] {message}", file=sys.stderr)


if __name__ == "__main__":
    raise SystemExit(main())
