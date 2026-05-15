import json
from dataclasses import dataclass
from typing import Any, Dict, List, Optional


@dataclass(frozen=True)
class InputSpec:
    name: str
    type: str

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "InputSpec":
        if not isinstance(data, dict):
            raise ValueError("input must be an object")
        name = data.get("name")
        type_name = data.get("type")
        if not isinstance(name, str) or not name:
            raise ValueError("input.name must be a non-empty string")
        if not isinstance(type_name, str) or not type_name:
            raise ValueError("input.type must be a non-empty string")
        return cls(name=name, type=type_name)

    def to_dict(self) -> Dict[str, str]:
        return {"name": self.name, "type": self.type}


@dataclass(frozen=True)
class Step:
    op: str
    source: Optional[str] = None
    target: Optional[str] = None
    text: Optional[str] = None
    count: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Step":
        if not isinstance(data, dict):
            raise ValueError("step must be an object")
        op = data.get("op")
        if not isinstance(op, str) or not op:
            raise ValueError("step.op must be a non-empty string")
        return cls(
            op=op,
            source=_optional_string(data.get("from"), "step.from"),
            target=_optional_string(data.get("to"), "step.to"),
            text=_optional_string(data.get("text"), "step.text"),
            count=_optional_string(data.get("count"), "step.count"),
        )

    def to_dict(self) -> Dict[str, str]:
        if self.op in {"double_int", "double_string"}:
            result = {"op": self.op}
            if self.source is not None:
                result["from"] = self.source
            if self.target is not None:
                result["to"] = self.target
            return result
        if self.op == "repeat_print":
            result = {"op": self.op}
            if self.text is not None:
                result["text"] = self.text
            if self.count is not None:
                result["count"] = self.count
            return result
        result = {"op": self.op}
        for key, value in (
            ("from", self.source),
            ("to", self.target),
            ("text", self.text),
            ("count", self.count),
        ):
            if value is not None:
                result[key] = value
        return result


@dataclass(frozen=True)
class Program:
    inputs: List[InputSpec]
    steps: List[Step]

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Program":
        if not isinstance(data, dict):
            raise ValueError("IR must be an object")
        program = data.get("program")
        if not isinstance(program, dict):
            raise ValueError("IR must contain program object")
        inputs = program.get("inputs")
        steps = program.get("steps")
        if not isinstance(inputs, list):
            raise ValueError("program.inputs must be a list")
        if not isinstance(steps, list):
            raise ValueError("program.steps must be a list")
        return cls(
            inputs=[InputSpec.from_dict(item) for item in inputs],
            steps=[Step.from_dict(item) for item in steps],
        )

    @classmethod
    def from_json(cls, value: str) -> "Program":
        return cls.from_dict(json.loads(value))

    def to_dict(self) -> Dict[str, Dict[str, List[Dict[str, str]]]]:
        return {
            "program": {
                "inputs": [item.to_dict() for item in self.inputs],
                "steps": [item.to_dict() for item in self.steps],
            }
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2) + "\n"


def _optional_string(value: Any, field_name: str) -> Optional[str]:
    if value is None:
        return None
    if not isinstance(value, str) or not value:
        raise ValueError(f"{field_name} must be a non-empty string")
    return value
