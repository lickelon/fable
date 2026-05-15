import keyword
import re
from typing import Any, Dict, List

from fable.ir.schema import Program
from fable.ir.validator import validate_program


def generate_python(program: Program) -> str:
    validate_program(program)
    lines = ["def main():"]
    if program.statements:
        lines.extend(_statement_lines(program.statements, 1))
    else:
        lines.append("    pass")
    lines.extend(["", "", 'if __name__ == "__main__":', "    main()"])
    return "\n".join(lines) + "\n"


def _statement_lines(statements: List[Dict[str, Any]], level: int) -> List[str]:
    lines: List[str] = []
    for statement in statements:
        lines.extend(_statement_line(statement, level))
    return lines


def _statement_line(statement: Dict[str, Any], level: int) -> List[str]:
    indent = "    " * level
    kind = statement["kind"]
    if kind == "input":
        name = _name(statement["name"])
        if statement["type"] == "int":
            return [f"{indent}{name} = int(input())"]
        return [f"{indent}{name} = input()"]
    if kind == "assign":
        return [f"{indent}{_name(statement['name'])} = {_expr(statement['value'])}"]
    if kind == "set":
        return [f"{indent}{_name(statement['name'])} = {_expr(statement['value'])}"]
    if kind == "repeat":
        lines = [f"{indent}for _ in range({_expr(statement['count'])}):"]
        body = statement["body"]
        if body:
            lines.extend(_statement_lines(body, level + 1))
        else:
            lines.append(f"{indent}    pass")
        return lines
    if kind == "while":
        lines = [f"{indent}while {_expr(statement['cond'])}:"]
        body = statement["body"]
        if body:
            lines.extend(_statement_lines(body, level + 1))
        else:
            lines.append(f"{indent}    pass")
        return lines
    if kind == "print":
        value = _expr(statement["value"])
        if "end" in statement:
            return [f"{indent}print({value}, end={statement['end']!r})"]
        return [f"{indent}print({value})"]
    raise ValueError(f"unsupported statement kind: {kind}")


def _expr(expr: Dict[str, Any]) -> str:
    kind = expr["kind"]
    if kind == "literal":
        return repr(expr["value"])
    if kind == "var":
        return _name(expr["name"])
    if kind == "binary":
        op = _binary_op(expr["op"])
        return f"({_expr(expr['left'])} {op} {_expr(expr['right'])})"
    if kind == "if":
        return f"({_expr(expr['then'])} if {_expr(expr['cond'])} else {_expr(expr['else'])})"
    raise ValueError(f"unsupported expression kind: {kind}")


def _binary_op(op: str) -> str:
    mapping = {
        "add": "+",
        "sub": "-",
        "mul": "*",
        "mod": "%",
        "gte": ">=",
        "gt": ">",
        "lte": "<=",
        "lt": "<",
        "eq": "==",
        "ne": "!=",
    }
    if op not in mapping:
        raise ValueError(f"unsupported binary op: {op}")
    return mapping[op]


def _name(value: str) -> str:
    if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", value) is None or keyword.iskeyword(value):
        raise ValueError(f"invalid identifier: {value}")
    return value
