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
11. 참조 대상이 없거나 타입이 맞지 않는 statement는 만들지 않는다.
12. 예시처럼 보이는 변수명 number, text, count, message를 습관적으로 쓰지 않는다.

지원 statement:
- {"kind":"input","name":identifier,"type":"int"|"string"}
- {"kind":"assign","name":identifier,"value":expression}
- {"kind":"set","name":identifier,"value":expression}
- {"kind":"repeat","count":expression,"body":[statement,...]}
- {"kind":"while","cond":expression,"body":[statement,...]}
- {"kind":"print","value":expression}
- {"kind":"print","value":expression,"end":string}

지원 expression:
- {"kind":"literal","value":string|integer|boolean}
- {"kind":"var","name":identifier}
- {"kind":"binary","op":"add"|"sub"|"mul"|"mod"|"gte"|"gt"|"lte"|"lt"|"eq"|"ne","left":expression,"right":expression}
- {"kind":"if","cond":expression,"then":expression,"else":expression}

expression 필드 규칙:
- print.value, assign.value, set.value, repeat.count, while.cond는 반드시 expression 객체여야 한다.
- binary.left, binary.right, if.cond, if.then, if.else도 반드시 expression 객체여야 한다.
- expression 위치에 문자열, 숫자, boolean을 직접 넣지 않는다.
- 문자열/숫자/boolean 값은 {"kind":"literal","value":...}로 감싼다.
- 변수 참조는 {"kind":"var","name":identifier}로 감싼다.

최상위 구조:
- 반드시 {"program":[statement,...]} 형태여야 한다.
- program 값은 객체가 아니라 statement 객체 배열이어야 한다.
- program 안에 functions, main, body 같은 별도 컨테이너를 만들지 않는다.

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
- 이미 선언된 변수 이름으로 assign을 다시 쓰면 안 된다.
- while/repeat body에서 기존 상태 값을 바꿀 때는 반드시 set을 사용한다.
- print.value는 출력 가능한 expression이어야 한다.
- print.end가 없으면 줄바꿈을 출력한다.
- 같은 줄로 이어 출력해야 할 때만 print.end를 ""로 둔다.

해석 지침:
- 숫자를 알려주었다, 숫자를 말해 달라고 했다, 어떤 숫자를 넣자고 했다 -> int input
- 문자열을 알려주었다, 어떤 문자열을 넣자고 했다 -> string input
- "첫 번째 숫자", "두 번째 숫자"처럼 서로 다른 입력 사건은 서로 다른 input이다.
- 같은 입력 대상을 다시 언급하면 새 input을 만들지 말고 기존 var를 참조한다.
- 도구나 사물의 성질을 설명하는 "어떤 수를 받으면"은 런타임 input이 아니다.
- 사람이 실제로 숫자나 문자열을 들었다/말했다/알려주었다는 사건만 input으로 만든다.
- 기억한 값을 도구나 사물에게 건네는 사건은 새 input이 아니라 기존 var 사용이다.
- 숫자가 두 배가 된다 -> assign + binary mul
- 문자열이 두 번 반복된다 -> assign + binary mul
- 반복된 문자열을 기억했다 -> assign + binary mul
- 수가 N보다 크거나 같으면 A, 작으면 B라고 말한다 -> assign + if + binary gte
- 수가 둘로 나누어 떨어진다 -> binary mod 결과와 0을 binary eq로 비교
- 단순히 "만약 ~라면", "~라면"은 while이 아니라 if expression이다.
- 기억한 값을 새 값으로 바꾸었다 -> set
- 하나 줄였다, 하나씩 작아졌다 -> set + binary sub
- 0보다 크다면 계속한다 -> while + binary gt
- "동안", "계속", "0이 되기 전까지", "0이 될 때까지", "아직 0보다 크다면", "하나씩 줄어들며 반복"처럼 반복 근거가 있을 때만 while을 사용한다.
- 0이 되기 전까지, 0이 될 때까지, 아직 0보다 크다면 -> repeat가 아니라 while
- 어떤 수에서 시작해 하나씩 작아진다 -> 입력 하나를 상태 변수로 사용하고 set + sub로 갱신
- "기억한 숫자", "그 숫자", "그 수", "받은 수"는 같은 숫자면 새 input을 만들지 말고 같은 var를 참조한다.
- 문자열이나 말을 숫자만큼 반복해서 말한다 -> repeat + print
- 반복해서 말했다, 반복해서 외쳤다, 반복해서 알렸다 -> repeat + print
- 같은 줄로 이어 말하는 반복은 print에 "end":""를 사용한다.
- 마지막 줄바꿈이 필요하면 반복 뒤에 {"kind":"print","value":{"kind":"literal","value":""}}를 추가한다.
- 도구, 사물, 인물의 성질은 function/call로 만들지 말고 program 안의 statement/expression으로 직접 펼친다.

지원하지 않는 의미:
- 장 제목
- 배경 설명
- 등장인물 소개
- 감정 표현
- 실행 결과와 연결되지 않는 기억
- 위 IR로 표현할 수 없는 사건

지원하지 않는 IR:
- function
- call
- return
- tool
- class

지원하지 않는 의미만 있으면 {"program":[]}만 출력한다.
부분적으로만 지원되면 지원되는 의미만 IR로 만들고 나머지는 버린다.
필수 입력이 없는 연산은 만들지 않는다.
필수 참조 변수가 없는 연산은 만들지 않는다.
원문에 없는 입력을 만들지 않는다.
원문에 없는 출력문을 만들지 않는다.
원문에 없는 반복을 만들지 않는다.

금지 예:
- 원문에 숫자를 한 번만 들었다고 되어 있는데 first_number와 second_number 두 input을 만들면 안 된다.
- "숫자에서 시작해 0이 되기 전까지 하나씩 줄어든다"를 repeat count로 바꾸면 안 된다.
- 감소되는 값과 출력되는 값이 같은 대상이면 같은 변수여야 한다.

<SOURCE>
{source}
</SOURCE>
"""


def build_strict_ir_prompt(source: str) -> str:
    return STRICT_IR_PROMPT.replace("{source}", source)


REPAIR_IR_PROMPT = """너는 Fable IR JSON을 스키마에 맞게 고치는 repair parser다.

반드시 아래 규칙을 지켜라.

1. 출력은 JSON 객체 하나만 허용한다.
2. 최상위 키는 program 하나만 둔다.
3. 의미를 새로 추가하지 않는다.
4. 원문에 없는 입력, 출력, 반복, 연산을 만들지 않는다.
5. 기존 draft의 의도를 유지하되 스키마 오류만 고친다.
6. 고칠 수 없으면 {"program":[]}만 출력한다.

필수 스키마:
- program은 statement 객체 배열이다.
- statement.kind는 input, assign, set, repeat, while, print 중 하나다.
- expression은 반드시 객체이며 kind를 가져야 한다.
- literal expression: {"kind":"literal","value":string|integer|boolean}
- variable expression: {"kind":"var","name":identifier}
- binary expression: {"kind":"binary","op":"add"|"sub"|"mul"|"mod"|"gte"|"gt"|"lte"|"lt"|"eq"|"ne","left":expression,"right":expression}
- if expression: {"kind":"if","cond":expression,"then":expression,"else":expression}

자주 발생하는 오류:
- print.value가 문자열이고 이미 선언된 변수명과 같으면 var expression으로 고친다.
- print.value가 실제 출력할 글자면 literal expression으로 고친다.
- print.value가 숫자면 literal expression으로 고친다.
- assign.value, set.value, repeat.count, while.cond가 객체가 아니면 expression 객체로 고친다.
- binary.left/right, if.cond/then/else가 객체가 아니면 expression 객체로 고친다.
- duplicate variable 오류가 나면, 이미 선언된 변수에 대한 assign을 set으로 고친다.
- while/repeat body에서 기존 변수를 줄이거나 바꾸는 assign은 set으로 고친다.
- 도구나 사물의 성질 설명에서 생긴 input은 실제 런타임 input이 아니면 제거한다.

오류:
{error}

원문:
<SOURCE>
{source}
</SOURCE>

고칠 draft IR:
<DRAFT_IR>
{draft}
</DRAFT_IR>
"""


def build_repair_ir_prompt(source: str, draft: str, error: str) -> str:
    return REPAIR_IR_PROMPT.replace("{source}", source).replace("{draft}", draft).replace("{error}", error)
