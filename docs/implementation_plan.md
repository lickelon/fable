# Fable 구현 계획

## 1. 목표

Fable은 프로그래밍 언어처럼 보이지 않는 소설형 DSL을 입력받아 실행 파일로 변환하는 컴파일러다.

목표 구조는 다음과 같다.

```text
소설형 DSL
  -> 의미 파서
  -> IR(JSON)
  -> IR 검증기
  -> C 코드 생성기
  -> gcc/clang
  -> 실행 파일
```

비결정성은 `소설형 DSL -> IR` 단계에만 둔다. `IR -> C` 단계는 항상 결정적으로 동작해야 한다.

## 2. 핵심 설계 원칙

### LLM은 파서로만 사용

LLM이 C 코드를 직접 만들게 하지 않는다.

나쁜 구조:

```text
소설 -> LLM -> C
```

목표 구조:

```text
소설 -> LLM 파서 -> IR -> 검증 -> C
```

규칙 기반 파서는 기준 예제와 테스트 재현을 위한 보조 파서로 둔다.

### IR을 중심 계약으로 둠

IR은 파서와 백엔드 사이의 고정된 계약이다.

IR을 두면 다음이 가능하다.

- LLM 출력 검증
- 타입 체크
- 오류 메시지 생성
- C 외 백엔드 확장
- 비결정성 제어
- 동일 IR에서 재현 가능한 컴파일

### MVP는 작게 완성

첫 버전은 `마법의 상자` 예제만 안정적으로 컴파일하면 충분하다.

지원하지 않는 문장은 무시하지 않고 경고로 남긴다.

## 3. MVP 범위

MVP에서 지원할 기능은 다음이다.

- 장 단위 소설 입력
- 숫자 입력
- 문자열 입력
- 숫자 두 배 연산
- 문자열 두 번 반복
- 결과 기억
- 문자열을 숫자 횟수만큼 출력
- C 코드 생성
- gcc/clang 실행 파일 생성
- 해석 로그 출력

MVP에서 제외할 기능은 다음이다.

- 조건문
- 일반 반복문
- 리스트
- 사용자 정의 함수
- 복잡한 타입 추론
- 여러 파일 컴파일
- 최적화

## 4. 예정 디렉터리 구조

```text
fable/
  parser/
    base.py
    rule_parser.py
    llm_parser.py
    prompt.py
  ir/
    schema.py
    validator.py
  backend/
    c_generator.py
  runtime/
    fable_runtime.h
  compiler.py
  cli.py
examples/
  input/
    magic_box.fable
  generated/
    magic_box.ir.json
    magic_box.c
    magic_box.output.txt
    magic_box.log
docs/
  implementation_plan.md
tests/
  test_parser.py
  test_validator.py
  test_c_generator.py
```

## 5. 모듈 역할

| 모듈 | 역할 |
| --- | --- |
| `parser/base.py` | 파서 공통 인터페이스 |
| `parser/rule_parser.py` | 기준 예제와 테스트용 규칙 기반 파서 |
| `parser/llm_parser.py` | 기본 로컬 LLM 기반 파서 |
| `parser/prompt.py` | DSL을 IR로 변환하기 위한 프롬프트 |
| `ir/schema.py` | IR 타입과 구조 정의 |
| `ir/validator.py` | IR 타입, 참조, 연산 검증 |
| `backend/c_generator.py` | IR을 C 코드로 변환 |
| `runtime/fable_runtime.h` | C 런타임 보조 함수 |
| `compiler.py` | 전체 컴파일 파이프라인 |
| `cli.py` | 명령행 인터페이스 |

## 6. 초기 IR 형태

MVP IR은 단순한 명령 리스트로 시작한다.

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

초기 지원 타입:

- `int`
- `string`

초기 지원 연산:

- `input`
- `double_int`
- `double_string`
- `repeat_print`

## 7. 검증 규칙

IR 검증기는 다음을 확인한다.

- 모든 변수 참조가 이전에 선언되어 있어야 한다.
- `double_int` 입력은 `int`여야 한다.
- `double_string` 입력은 `string`이어야 한다.
- `repeat_print.text`는 `string`이어야 한다.
- `repeat_print.count`는 `int`여야 한다.
- 알 수 없는 연산은 오류로 처리한다.
- 동일 이름 재선언은 오류로 처리한다.

## 8. C 생성 규칙

IR 이후의 C 생성은 결정적으로 처리한다.

예상 C 구조:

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

## 9. CLI 설계

예정 명령은 다음이다.

```bash
fable compile examples/input/magic_box.fable -o build/magic_box
fable emit-ir examples/input/magic_box.fable
fable emit-c examples/input/magic_box.fable -o build/magic_box.c
```

설치 후 실행 형태:

```bash
python3 -m pip install -e .
fable setup
fable doctor
fable compile examples/input/magic_box.fable -o build/magic_box
fable emit-ir examples/input/magic_box.fable
fable emit-c examples/input/magic_box.fable -o build/magic_box.c
```

기준 예제를 deterministic하게 재현할 때는 규칙 기반 파서를 명시한다.

```bash
fable compile examples/input/magic_box.fable -o build/magic_box --parser rule
fable emit-ir examples/input/magic_box.fable --parser rule
fable emit-c examples/input/magic_box.fable -o build/magic_box.c --parser rule
```

## 10. 파서 단계

### 기본: LLM 파서

LLM 파서는 기본 파서다.

```bash
fable emit-ir examples/input/magic_box.fable --model-path models/local-small
```

모델명은 코드에 고정하지 않는다.

사용 방법:

```bash
fable setup
fable emit-ir examples/input/magic_box.fable
fable emit-ir examples/input/magic_box.fable --model-path models/local-small
FABLE_MODEL=models/local-small fable emit-ir examples/input/magic_box.fable
```

현재 기본 provider는 `transformers`다.

전제 조건:

- `python3 -m pip install -e .`로 LLM 의존성이 설치되어 있어야 한다.
- `fable setup`으로 기본 모델과 설정이 준비되어 있어야 한다.
- 모델명은 `--model`, `--model-path`, 또는 `FABLE_MODEL`로 전달한다.
- 기본은 로컬 파일/캐시만 사용한다.
- 캐시에 없는 모델 다운로드는 `--allow-download`로 명시한다.

Ollama provider는 보조 provider로 지원한다.

```bash
fable emit-ir examples/input/magic_box.fable \
  --provider ollama \
  --model <ollama-model>
```

### 보조: 규칙 기반 파서

규칙 기반 파서는 특정 표현을 IR로 매핑한다.

예:

| 소설 표현 | IR |
| --- | --- |
| `어떤 숫자` | `int input` |
| `어떤 문자열` | `string input` |
| `숫자가 두 배` | `double_int` |
| `두 번 반복된 문자열` | `double_string` |
| `문자열을 숫자만큼 반복해서 말했다` | `repeat_print` |

규칙 기반 파서는 같은 `Parser` 인터페이스를 구현한다.

## 11. 비결정성 모드

Fable은 세 가지 해석 모드를 둔다.

```text
strict   : 보수적 해석
creative : 암시적 의미 적극 해석
chaos    : seed 기반 비결정 해석 허용
```

초기 MVP는 `strict`만 구현한다.

`creative`, `chaos`는 LLM 파서 도입 이후 추가한다.

## 12. 해석 로그

컴파일러는 소설 문장을 어떻게 해석했는지 로그로 남긴다.

예:

```text
"친구는 어떤 숫자를 넣자고 말했다." -> int input num_in
"와! 숫자가 두 배로 커졌어!" -> double_int num_in -> num_out
"친구는 이번에는 어떤 문자열을 넣어보자고 말했다." -> string input str_in
"두 번 반복된 문자열에 놀란 아이는 그 문자열도 기억했다." -> double_string str_in -> str_out
"기억하고 있는 문자열을 기억하고 있는 숫자만큼 반복해서 말했다." -> repeat_print str_out num_out
```

이 로그는 디버깅과 비결정성 비교에 사용한다.

## 13. 구현 단계

### 1단계: 프로젝트 뼈대

산출물:

- Python 패키지 구조
- `examples/input/magic_box.fable`
- `examples/generated/` 기준 산출물
- 기본 CLI
- `setup`, `doctor` 명령
- 테스트 디렉터리

완료 기준:

- `fable --help` 실행 가능
- `fable setup --skip-download` 실행 가능
- `fable doctor`가 환경 상태 출력

### 2단계: IR과 검증기

산출물:

- IR 데이터 구조
- 검증 함수
- 검증 실패 예외
- 단위 테스트

완료 기준:

- 정상 IR 통과
- 타입 오류 IR 실패
- 미선언 변수 참조 실패

### 3단계: 규칙 기반 파서

산출물:

- `examples/input/magic_box.fable`을 IR로 변환
- 해석 로그 생성

완료 기준:

- `emit-ir`이 `examples/generated/magic_box.ir.json`과 같은 구조 출력

### 4단계: C 생성기

산출물:

- IR을 C 코드로 변환
- 문자열 버퍼 처리
- 반복 출력 생성

완료 기준:

- `emit-c`가 `examples/generated/magic_box.c`와 같은 구조의 컴파일 가능한 C 출력

### 5단계: 컴파일 명령

산출물:

- `compile` 명령
- `build/` 출력
- `cc`, `gcc`, `clang` 중 사용 가능한 컴파일러 감지

완료 기준:

- `examples/input/magic_box.fable`이 실행 파일로 생성됨

### 6단계: 로컬 LLM 파서

산출물:

- `llm_parser.py`
- 프롬프트 템플릿
- JSON 출력 파싱
- IR 검증 연결

완료 기준:

- LLM 출력이 validator를 통과하면 C 생성 가능
- 실패 시 원인 메시지 출력

## 14. 테스트 계획

초기 테스트는 다음을 포함한다.

- 규칙 기반 파서가 `examples/input/magic_box.fable`을 예상 IR로 변환하는지
- validator가 타입 오류를 잡는지
- C generator 출력에 필수 함수와 main이 있는지
- 생성된 C가 시스템 C 컴파일러로 컴파일되는지
- 실행 파일이 입력 `3`, `hi`에 대해 `hihihihihihi`를 출력하는지

## 15. 성공 기준

MVP 성공 기준:

```bash
python3 -m fable.cli compile examples/input/magic_box.fable -o build/magic_box --parser rule
./build/magic_box
```

입력:

```text
3
hi
```

출력:

```text
hihihihihihihihihihihihi
```

## 16. 이후 확장

MVP 이후 우선순위는 다음이다.

1. LLM 파서 안정화
2. seed 기반 재현성
3. 해석 로그 비교 도구
4. 조건문
5. 일반 반복문
6. 리스트
7. 함수 정의
8. 다른 백엔드

조건문과 반복문보다 먼저 파서 안정성과 재현성을 확보한다.
