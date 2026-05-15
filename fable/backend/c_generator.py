from typing import Dict, List

from fable.ir.schema import Program, Step
from fable.ir.validator import validate_program


def generate_c(program: Program) -> str:
    validate_program(program)
    lines = [
        "#include <stdio.h>",
        "#include <string.h>",
        "",
        "static int fable_double_int(int x) {",
        "    return x * 2;",
        "}",
        "",
        "static void fable_double_string(const char *in, char *out, size_t out_sz) {",
        '    snprintf(out, out_sz, "%s%s", in, in);',
        "}",
        "",
        "int main(void) {",
    ]
    lines.extend(_input_declarations(program))
    lines.append("")
    lines.extend(_input_reads(program))
    lines.append("")
    lines.extend(_step_lines(program.steps))
    lines.extend(
        [
            "",
            '    printf("\\n");',
            "    return 0;",
            "}",
        ]
    )
    return "\n".join(lines) + "\n"


def _input_declarations(program: Program) -> List[str]:
    lines = []
    for item in program.inputs:
        if item.type == "int":
            lines.append(f"    int {item.name};")
        elif item.type == "string":
            lines.append(f"    char {item.name}[128];")
    return lines


def _input_reads(program: Program) -> List[str]:
    lines = []
    for item in program.inputs:
        if item.type == "int":
            lines.append(f'    scanf("%d", &{item.name});')
        elif item.type == "string":
            lines.append(f'    scanf("%127s", {item.name});')
    return lines


def _step_lines(steps: List[Step]) -> List[str]:
    lines = []
    declared_strings: Dict[str, bool] = {}
    for index, step in enumerate(steps):
        if index > 0:
            lines.append("")
        if step.op == "double_int":
            lines.append(f"    int {step.target} = fable_double_int({step.source});")
        elif step.op == "double_string":
            if step.target not in declared_strings:
                lines.append(f"    char {step.target}[256];")
                declared_strings[step.target] = True
            lines.append(f"    fable_double_string({step.source}, {step.target}, sizeof {step.target});")
        elif step.op == "repeat_print":
            lines.extend(
                [
                    f"    for (int i = 0; i < {step.count}; i++) {{",
                    f"        printf(\"%s\", {step.text});",
                    "    }",
                ]
            )
    return lines
