from typing import Dict

from fable.ir.schema import Program, Step


class ValidationError(Exception):
    pass


def validate_program(program: Program) -> Program:
    symbols = _validate_inputs(program)
    for index, step in enumerate(program.steps):
        _validate_step(step, symbols, index)
    return program


def _validate_inputs(program: Program) -> Dict[str, str]:
    symbols = {}
    for item in program.inputs:
        if item.type not in {"int", "string"}:
            raise ValidationError(f"unsupported input type: {item.type}")
        if item.name in symbols:
            raise ValidationError(f"duplicate variable: {item.name}")
        symbols[item.name] = item.type
    return symbols


def _validate_step(step: Step, symbols: Dict[str, str], index: int) -> None:
    if step.op == "double_int":
        _require_io(step, index)
        _require_type(symbols, step.source, "int")
        _declare(symbols, step.target, "int")
        return
    if step.op == "double_string":
        _require_io(step, index)
        _require_type(symbols, step.source, "string")
        _declare(symbols, step.target, "string")
        return
    if step.op == "repeat_print":
        if step.text is None or step.count is None:
            raise ValidationError(f"step {index} requires text and count")
        _require_type(symbols, step.text, "string")
        _require_type(symbols, step.count, "int")
        return
    raise ValidationError(f"unsupported op: {step.op}")


def _require_io(step: Step, index: int) -> None:
    if step.source is None or step.target is None:
        raise ValidationError(f"step {index} requires from and to")


def _require_type(symbols: Dict[str, str], name: str, expected: str) -> None:
    if name not in symbols:
        raise ValidationError(f"undefined variable: {name}")
    actual = symbols[name]
    if actual != expected:
        raise ValidationError(f"{name} must be {expected}, got {actual}")


def _declare(symbols: Dict[str, str], name: str, type_name: str) -> None:
    if name in symbols:
        raise ValidationError(f"duplicate variable: {name}")
    symbols[name] = type_name
