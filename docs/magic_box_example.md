# 마법의 상자 예제 구조

이 문서는 Fable의 첫 번째 기준 예제를 `예제 입력`과 `예제 생성`으로 나누어 정리한다.

목표는 소설처럼 보이는 자연어 텍스트가 IR을 거쳐 C 코드와 실행 파일로 변환되는 흐름을 보여주는 것이다.

## 1. 예제 입력

예제 입력 파일:

- [examples/input/magic_box.fable](../examples/input/magic_box.fable)

내용:

```text
첫 번째 장 - 마법의 상자
마법사에게는 마법의 상자가 있었다.
그 상자는 어떤 값을 넣더라도 두 배로 복사해주는 마법의 상자이다.
문자열을 넣으면 문자열이 두 번 반복되고, 수를 넣으면 수가 두 배가 된다.

두 번째 장 - 사라진 마법의 상자
마법사는 어느 날 마법의 상자를 잃어버렸다.
그 마법의 상자는 어디로 갔을까?

세 번째 장 - 한 아이, 마법의 상자를 줍다
한 아이가 어느 날 상자를 하나 주웠다.
그 상자는 마법사가 잃어버린 마법의 상자였다.
한 아이는 자신의 친구에게 물었다.
"여기다 뭘 넣어볼까?"
친구는 어떤 숫자를 넣자고 말했다.
아이는 친구가 말한 숫자를 상자에 넣었다.
"와! 숫자가 두 배로 커졌어!"
놀란 아이는 커진 숫자를 기억했다.
친구는 이번에는 어떤 문자열을 넣어보자고 말했다.
아이는 이번에도 역시 친구가 말한 문자열을 상자에 넣었다.
두 번 반복된 문자열에 놀란 아이는 그 문자열도 기억했다.

마지막 장 - 아이의 자랑
놀라운 숫자와 문자열을 기억하고 있던 아이는 세상에 마법의 상자를 자랑했다.
기억하고 있는 문자열을 기억하고 있는 숫자만큼 반복해서 말했다.
```

## 2. 예제 생성

컴파일러가 생성해야 하는 기준 산출물은 다음이다.

| 산출물 | 파일 |
| --- | --- |
| IR JSON | [examples/generated/magic_box.ir.json](../examples/generated/magic_box.ir.json) |
| C 코드 | [examples/generated/magic_box.c](../examples/generated/magic_box.c) |
| 실행 출력 | [examples/generated/magic_box.output.txt](../examples/generated/magic_box.output.txt) |
| 해석 로그 | [examples/generated/magic_box.log](../examples/generated/magic_box.log) |

기준 산출물 재현은 규칙 기반 파서를 사용한다.

```bash
fable emit-ir examples/input/magic_box.fable --parser rule
fable emit-c examples/input/magic_box.fable --parser rule
fable compile examples/input/magic_box.fable -o build/magic_box --parser rule
```

기본 LLM 파서를 사용할 때는 로컬 모델명을 지정한다.

```bash
fable setup
fable emit-ir examples/input/magic_box.fable
```

### IR JSON

```json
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
```

### C 코드

```c
#include <stdio.h>
#include <string.h>

static int fable_double_int(int x) {
    return x * 2;
}

static void fable_double_string(const char *in, char *out, size_t out_sz) {
    snprintf(out, out_sz, "%s%s", in, in);
}

int main(void) {
    int num_in;
    char str_in[128];

    scanf("%d", &num_in);
    scanf("%127s", str_in);

    int num_out = fable_double_int(num_in);

    char str_out[256];
    fable_double_string(str_in, str_out, sizeof str_out);

    for (int i = 0; i < num_out; i++) {
        printf("%s", str_out);
    }

    printf("\n");
    return 0;
}
```

### 실행 출력

실행 입력:

```text
3
hi
```

실행 출력:

```text
hihihihihihihihihihihihi
```

### 해석 로그

```text
"친구는 어떤 숫자를 넣자고 말했다." -> int input num_in
"와! 숫자가 두 배로 커졌어!" -> double_int num_in -> num_out
"친구는 이번에는 어떤 문자열을 넣어보자고 말했다." -> string input str_in
"두 번 반복된 문자열에 놀란 아이는 그 문자열도 기억했다." -> double_string str_in -> str_out
"기억하고 있는 문자열을 기억하고 있는 숫자만큼 반복해서 말했다." -> repeat_print str_out num_out
```

## 3. 짧은 축약 예시

입력:

```text
한 아이가 마법의 상자를 주웠다.
친구는 어떤 숫자를 넣어보자고 말했다.
아이는 친구가 말한 숫자를 상자에 넣었다.
상자는 두 배가 된 숫자를 돌려주었다.
```

생성 의미:

```c
int num_in;
scanf("%d", &num_in);

int num_out = num_in * 2;
```
