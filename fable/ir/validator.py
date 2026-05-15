import keyword
import re
from typing import Any, Dict, List

from fable.ir.schema import Program


class ValidationError(Exception):
    pass


def validate_program(program: Program) -> Program:
    symbols: Dict[str, str] = {}
    for index, statement in enumerate(program.statements):
        _validate_statement(statement, symbols, f"program[{index}]")
    return program


def _validate_statement(statement: Dict[str, Any], symbols: Dict[str, str], path: str) -> None:
    kind = statement.get("kind")
    if kind == "input":
        name = _require_name(statement.get("name"), f"{path}.name")
        type_name = _require_type_name(statement.get("type"), f"{path}.type")
        _declare(symbols, name, type_name)
        return
    if kind == "assign":
        name = _require_name(statement.get("name"), f"{path}.name")
        value_type = _validate_expr(_require_expr(statement.get("value"), f"{path}.value"), symbols, f"{path}.value")
        _declare(symbols, name, value_type)
        return
    if kind == "set":
        name = _require_name(statement.get("name"), f"{path}.name")
        if name not in symbols:
            raise ValidationError(f"undefined variable: {name}")
        value_type = _validate_expr(_require_expr(statement.get("value"), f"{path}.value"), symbols, f"{path}.value")
        if value_type != symbols[name]:
            raise ValidationError(f"{path}.value must be {symbols[name]}, got {value_type}")
        return
    if kind == "repeat":
        count_type = _validate_expr(_require_expr(statement.get("count"), f"{path}.count"), symbols, f"{path}.count")
        if count_type != "int":
            raise ValidationError(f"{path}.count must be int, got {count_type}")
        body = statement.get("body")
        if not isinstance(body, list):
            raise ValidationError(f"{path}.body must be a list")
        body_symbols = symbols.copy()
        for index, child in enumerate(body):
            _validate_statement(_require_statement(child, f"{path}.body[{index}]"), body_symbols, f"{path}.body[{index}]")
        return
    if kind == "while":
        cond_type = _validate_expr(_require_expr(statement.get("cond"), f"{path}.cond"), symbols, f"{path}.cond")
        if cond_type != "bool":
            raise ValidationError(f"{path}.cond must be bool, got {cond_type}")
        body = statement.get("body")
        if not isinstance(body, list):
            raise ValidationError(f"{path}.body must be a list")
        body_symbols = symbols.copy()
        for index, child in enumerate(body):
            _validate_statement(_require_statement(child, f"{path}.body[{index}]"), body_symbols, f"{path}.body[{index}]")
        return
    if kind == "print":
        _validate_expr(_require_expr(statement.get("value"), f"{path}.value"), symbols, f"{path}.value")
        end = statement.get("end")
        if end is not None and not isinstance(end, str):
            raise ValidationError(f"{path}.end must be string")
        return
    raise ValidationError(f"unsupported statement kind: {kind}")


def _validate_expr(expr: Dict[str, Any], symbols: Dict[str, str], path: str) -> str:
    kind = expr.get("kind")
    if kind == "literal":
        value = expr.get("value")
        if isinstance(value, bool):
            return "bool"
        if isinstance(value, int):
            return "int"
        if isinstance(value, str):
            return "string"
        raise ValidationError(f"{path}.value has unsupported literal type")
    if kind == "var":
        name = _require_name(expr.get("name"), f"{path}.name")
        if name not in symbols:
            raise ValidationError(f"undefined variable: {name}")
        return symbols[name]
    if kind == "binary":
        op = expr.get("op")
        left_type = _validate_expr(_require_expr(expr.get("left"), f"{path}.left"), symbols, f"{path}.left")
        right_type = _validate_expr(_require_expr(expr.get("right"), f"{path}.right"), symbols, f"{path}.right")
        if op in {"add", "sub", "mul", "mod"}:
            if left_type == right_type == "int":
                return "int"
            if op == "add" and left_type == right_type == "string":
                return "string"
            if op == "mul" and {left_type, right_type} == {"string", "int"}:
                return "string"
            raise ValidationError(f"{path} cannot apply {op} to {left_type} and {right_type}")
        if op in {"gte", "gt", "lte", "lt"}:
            if left_type == right_type == "int":
                return "bool"
            raise ValidationError(f"{path} cannot compare {left_type} and {right_type}")
        if op in {"eq", "ne"}:
            if left_type == right_type:
                return "bool"
            raise ValidationError(f"{path} cannot compare {left_type} and {right_type}")
        raise ValidationError(f"unsupported binary op: {op}")
    if kind == "if":
        cond_type = _validate_expr(_require_expr(expr.get("cond"), f"{path}.cond"), symbols, f"{path}.cond")
        if cond_type != "bool":
            raise ValidationError(f"{path}.cond must be bool, got {cond_type}")
        then_type = _validate_expr(_require_expr(expr.get("then"), f"{path}.then"), symbols, f"{path}.then")
        else_type = _validate_expr(_require_expr(expr.get("else"), f"{path}.else"), symbols, f"{path}.else")
        if then_type != else_type:
            raise ValidationError(f"{path} branches must have the same type")
        return then_type
    raise ValidationError(f"unsupported expression kind: {kind}")


def _require_statement(value: Any, path: str) -> Dict[str, Any]:
    if not isinstance(value, dict):
        raise ValidationError(f"{path} must be an object")
    return value


def _require_expr(value: Any, path: str) -> Dict[str, Any]:
    if not isinstance(value, dict):
        raise ValidationError(f"{path} must be an object")
    if not isinstance(value.get("kind"), str):
        raise ValidationError(f"{path}.kind must be a string")
    return value


def _require_name(value: Any, path: str) -> str:
    if not isinstance(value, str) or not _is_identifier(value):
        raise ValidationError(f"{path} must be a valid identifier")
    return value


def _require_type_name(value: Any, path: str) -> str:
    if value not in {"int", "string"}:
        raise ValidationError(f"{path} must be int or string")
    return value


def _declare(symbols: Dict[str, str], name: str, type_name: str) -> None:
    if name in symbols:
        raise ValidationError(f"duplicate variable: {name}")
    symbols[name] = type_name


def _is_identifier(value: str) -> bool:
    return re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", value) is not None and not keyword.iskeyword(value)
