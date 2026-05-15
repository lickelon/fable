import copy
import json
from dataclasses import dataclass
from typing import Any, Dict, List


@dataclass(frozen=True)
class Program:
    statements: List[Dict[str, Any]]

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Program":
        if not isinstance(data, dict):
            raise ValueError("IR must be an object")
        statements = data.get("program")
        if not isinstance(statements, list):
            raise ValueError("IR must contain program list")
        return cls(statements=[_normalize_statement(statement) for statement in statements])

    @classmethod
    def from_json(cls, value: str) -> "Program":
        return cls.from_dict(json.loads(value))

    def to_dict(self) -> Dict[str, List[Dict[str, Any]]]:
        return {"program": copy.deepcopy(self.statements)}

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2) + "\n"


def _normalize_statement(value: Any) -> Dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError("statement must be an object")
    kind = value.get("kind")
    if not isinstance(kind, str) or not kind:
        raise ValueError("statement.kind must be a non-empty string")
    return copy.deepcopy(value)
