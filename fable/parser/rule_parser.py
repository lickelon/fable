from typing import List

from fable.ir.schema import InputSpec, Program, Step
from fable.parser.base import ParseResult, Parser


class RuleParser(Parser):
    def parse(self, source: str) -> ParseResult:
        inputs: List[InputSpec] = []
        steps: List[Step] = []
        logs: List[str] = []
        warnings: List[str] = []
        state = {
            "num_input": False,
            "str_input": False,
            "double_int": False,
            "double_string": False,
            "repeat_print": False,
        }

        for line_number, raw_line in enumerate(source.splitlines(), start=1):
            line = raw_line.strip()
            if not line:
                continue
            matched = self._match_line(line, inputs, steps, logs, state)
            if not matched and self._looks_executable(line):
                warnings.append(f"{line_number}: unsupported sentence: {line}")

        return ParseResult(ir=Program(inputs=inputs, steps=steps), logs=logs, warnings=warnings)

    def _match_line(self, line, inputs, steps, logs, state):
        shown = _shown(line)
        if "어떤 숫자" in line and not state["num_input"]:
            inputs.append(InputSpec(name="num_in", type="int"))
            logs.append(f'"{shown}" -> int input num_in')
            state["num_input"] = True
            return True
        if "어떤 문자열" in line and not state["str_input"]:
            inputs.append(InputSpec(name="str_in", type="string"))
            logs.append(f'"{shown}" -> string input str_in')
            state["str_input"] = True
            return True
        if state["num_input"] and not state["double_int"] and "숫자가 두 배" in line:
            steps.append(Step(op="double_int", source="num_in", target="num_out"))
            logs.append(f'"{shown}" -> double_int num_in -> num_out')
            state["double_int"] = True
            return True
        if state["str_input"] and not state["double_string"] and "두 번 반복된 문자열" in line:
            steps.append(Step(op="double_string", source="str_in", target="str_out"))
            logs.append(f'"{shown}" -> double_string str_in -> str_out')
            state["double_string"] = True
            return True
        if (
            state["double_int"]
            and state["double_string"]
            and not state["repeat_print"]
            and "문자열" in line
            and "숫자만큼" in line
            and "반복해서 말했다" in line
        ):
            steps.append(Step(op="repeat_print", text="str_out", count="num_out"))
            logs.append(f'"{shown}" -> repeat_print str_out num_out')
            state["repeat_print"] = True
            return True
        return False

    def _looks_executable(self, line):
        keywords = (
            "넣자",
            "넣어보자",
            "넣었다",
            "기억했다",
            "말했다",
            "반복",
            "두 배",
        )
        return any(keyword in line for keyword in keywords)


def _shown(line):
    return line.strip().strip('"')
