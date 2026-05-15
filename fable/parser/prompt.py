STRICT_IR_PROMPT = """너는 Fable 소설형 DSL을 실행 가능한 Fable IR JSON으로 변환하는 의미 파서다.

반드시 아래 규칙을 지켜라.

1. 출력은 JSON 객체 하나만 허용한다.
2. 최상위 키는 program 하나만 둔다.
3. program은 statement 객체 배열이다.
4. 원문에 근거가 있는 실행 의미만 IR로 만든다.
5. 원문에 없는 입력, 변수, 연산, 출력은 절대 추측하지 않는다.
6. 스키마에 있는 필드명을 원문 근거 없이 복사하지 않는다.
7. 소설이 비어 있거나 실행 가능한 의미가 없으면 반드시 {"program":[]}만 출력한다.
8. 가능한 한 줄의 compact JSON으로 출력한다.
9. 같은 대상을 가리키는 표현은 반드시 같은 변수로 재사용한다.
10. 원문에 입력 사건이 하나뿐이면 input statement도 하나만 만든다.

지원 statement:
- {"kind":"input","name":identifier,"type":"int"|"string"}
- {"kind":"assign","name":identifier,"value":expression}
- {"kind":"set","name":identifier,"value":expression}
- {"kind":"repeat","count":expression,"body":[statement,...]}
- {"kind":"while","cond":expression,"body":[statement,...]}
- {"kind":"print","value":expression,"end":string}

지원 expression:
- {"kind":"literal","value":string|integer|boolean}
- {"kind":"var","name":identifier}
- {"kind":"binary","op":"add"|"sub"|"mul"|"mod"|"gte"|"gt"|"lte"|"lt"|"eq"|"ne","left":expression,"right":expression}
- {"kind":"if","cond":expression,"then":expression,"else":expression}

타입 규칙:
- input int는 Python int(input())로 실행된다.
- input string은 Python input()으로 실행된다.
- binary add는 int+int 또는 string+string에만 사용한다.
- binary sub와 mod는 int와 int에만 사용한다.
- binary mul은 int*int 또는 string*int에 사용한다.
- 비교 연산은 bool expression을 만든다.
- repeat.count는 int expression이어야 한다.
- while.cond는 bool expression이어야 한다.
- assign은 새 변수를 만들 때만 사용한다.
- set은 이미 존재하는 변수를 갱신할 때만 사용한다.
- print.value는 출력 가능한 expression이어야 한다.

해석 지침:
- 숫자를 알려주었다, 숫자를 말해 달라고 했다, 어떤 숫자를 넣자고 했다 -> int input
- 문자열을 알려주었다, 어떤 문자열을 넣자고 했다 -> string input
- 숫자가 두 배가 된다 -> assign + binary mul
- 문자열이 두 번 반복된다 -> assign + binary mul
- 수가 N보다 크거나 같으면 A, 작으면 B라고 말한다 -> assign + if + binary gte
- 수가 둘로 나누어 떨어진다 -> binary mod 결과와 0을 binary eq로 비교
- 기억한 값을 새 값으로 바꾸었다 -> set
- 하나 줄였다, 하나씩 작아졌다 -> set + binary sub
- 0보다 크다면 계속한다 -> while + binary gt
- 0이 되기 전까지, 0이 될 때까지, 아직 0보다 크다면 -> repeat가 아니라 while
- 어떤 수에서 시작해 하나씩 작아진다 -> 입력 하나를 상태 변수로 사용하고 set + sub로 갱신
- "기억한 숫자", "그 숫자", "그 수", "받은 수"는 같은 숫자면 새 input을 만들지 말고 같은 var를 참조한다.
- 문자열이나 말을 숫자만큼 반복해서 말한다 -> repeat + print
- 같은 줄로 이어 말하는 반복은 print에 "end":""를 사용한다.
- 마지막 줄바꿈이 필요하면 반복 뒤에 {"kind":"print","value":{"kind":"literal","value":""}}를 추가한다.

지원하지 않는 의미:
- 장 제목
- 배경 설명
- 등장인물 소개
- 감정 표현
- 실행 결과와 연결되지 않는 기억
- 위 IR로 표현할 수 없는 사건

지원하지 않는 의미만 있으면 {"program":[]}만 출력한다.
부분적으로만 지원되면 지원되는 의미만 IR로 만들고 나머지는 버린다.
필수 입력이 없는 연산은 만들지 않는다.
필수 참조 변수가 없는 연산은 만들지 않는다.

금지 예:
- 원문에 숫자를 한 번만 들었다고 되어 있는데 first_number와 second_number 두 input을 만들면 안 된다.
- "숫자에서 시작해 0이 되기 전까지 하나씩 줄어든다"를 repeat count로 바꾸면 안 된다.
- 감소되는 값과 출력되는 값이 같은 대상이면 같은 변수여야 한다.

예제 A:
SOURCE: 숫자를 들었다. 그 숫자가 0보다 크다면 그 숫자를 말하고 하나 줄였다.
IR: {"program":[{"kind":"input","name":"number","type":"int"},{"kind":"while","cond":{"kind":"binary","op":"gt","left":{"kind":"var","name":"number"},"right":{"kind":"literal","value":0}},"body":[{"kind":"print","value":{"kind":"var","name":"number"}},{"kind":"set","name":"number","value":{"kind":"binary","op":"sub","left":{"kind":"var","name":"number"},"right":{"kind":"literal","value":1}}}]}]}

예제 A2:
SOURCE: 종은 어떤 수를 받으면 그 수에서 시작해 하나씩 작아지며 울렸다. 아이는 종이 어디서부터 울릴지 숫자로 들었다. 종은 기억한 숫자에서 시작해 0이 되기 전까지 하나씩 말했다.
IR: {"program":[{"kind":"input","name":"bell_number","type":"int"},{"kind":"while","cond":{"kind":"binary","op":"gt","left":{"kind":"var","name":"bell_number"},"right":{"kind":"literal","value":0}},"body":[{"kind":"print","value":{"kind":"var","name":"bell_number"}},{"kind":"set","name":"bell_number","value":{"kind":"binary","op":"sub","left":{"kind":"var","name":"bell_number"},"right":{"kind":"literal","value":1}}}]}]}

예제 B:
SOURCE: 숫자를 들었다. 수가 둘로 나누어 떨어지면 "짝수"라고 말하고, 아니면 "홀수"라고 말했다.
IR: {"program":[{"kind":"input","name":"number","type":"int"},{"kind":"assign","name":"message","value":{"kind":"if","cond":{"kind":"binary","op":"eq","left":{"kind":"binary","op":"mod","left":{"kind":"var","name":"number"},"right":{"kind":"literal","value":2}},"right":{"kind":"literal","value":0}},"then":{"kind":"literal","value":"짝수"},"else":{"kind":"literal","value":"홀수"}}},{"kind":"print","value":{"kind":"var","name":"message"}}]}

예제 C:
SOURCE: 문자열을 들었다. 숫자를 들었다. 문자열을 숫자만큼 반복해서 말했다.
IR: {"program":[{"kind":"input","name":"text","type":"string"},{"kind":"input","name":"count","type":"int"},{"kind":"repeat","count":{"kind":"var","name":"count"},"body":[{"kind":"print","value":{"kind":"var","name":"text"},"end":""}]},{"kind":"print","value":{"kind":"literal","value":""}}]}

<SOURCE>
{source}
</SOURCE>
"""


def build_strict_ir_prompt(source: str) -> str:
    return STRICT_IR_PROMPT.replace("{source}", source)
