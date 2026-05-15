STRICT_IR_PROMPT = """Fable 소설형 DSL을 JSON IR로 변환하라.
반드시 JSON 객체만 출력하라.
최상위 키는 program 하나만 둔다.
program.inputs는 입력 변수 목록이다.
program.steps는 실행 단계 목록이다.
지원 타입은 int, string이다.
지원 연산은 double_int, double_string, repeat_print이다.

출력 형식:
{
  "program": {
    "inputs": [
      { "name": "num_in", "type": "int" },
      { "name": "str_in", "type": "string" }
    ],
    "steps": [
      { "op": "double_int", "from": "num_in", "to": "num_out" },
      { "op": "double_string", "from": "str_in", "to": "str_out" },
      { "op": "repeat_print", "text": "str_out", "count": "num_out" }
    ]
  }
}

해석 규칙:
- 어떤 숫자를 넣자고 하면 int 입력으로 해석한다.
- 어떤 문자열을 넣자고 하면 string 입력으로 해석한다.
- 숫자가 두 배가 되면 double_int로 해석한다.
- 문자열이 두 번 반복되면 double_string으로 해석한다.
- 문자열을 숫자만큼 반복해서 말하면 repeat_print로 해석한다.

소설:
{source}
"""


def build_strict_ir_prompt(source: str) -> str:
    return STRICT_IR_PROMPT.replace("{source}", source)
