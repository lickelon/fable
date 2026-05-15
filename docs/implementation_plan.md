# Fable 구현 계획

## 1. 목표

Fable은 소설처럼 작성한 자연어 프로그램을 LLM이 Fable IR로 해석하고, 이를 Python 코드로 변환해 실행하는 언어다.

목표 구조:

```text
.fable source
  -> Local LLM parser
  -> Fable IR
  -> IR validator
  -> Python code generator
  -> Python execution
```

## 2. 설계 원칙

LLM은 의미 파서로만 사용한다.

```text
소설 -> LLM -> Python
```

위 구조는 사용하지 않는다.

목표 구조:

```text
소설 -> LLM -> IR -> 검증 -> Python
```

IR은 특정 예제 전용 opcode가 아니라 일반 실행 의미를 표현해야 한다.

## 3. Fable IR

IR 최상위 구조:

```json
{
  "program": []
}
```

`program`은 statement 배열이다.

지원 statement:

- `input`
- `assign`
- `set`
- `repeat`
- `while`
- `print`

지원 expression:

- `literal`
- `var`
- `binary`
- `if`

지원 binary op:

- 산술: `add`, `sub`, `mul`, `mod`
- 비교: `gte`, `gt`, `lte`, `lt`, `eq`, `ne`

예:

```json
{
  "program": [
    { "kind": "input", "name": "acorn_count", "type": "int" },
    {
      "kind": "assign",
      "name": "scale_message",
      "value": {
        "kind": "if",
        "cond": {
          "kind": "binary",
          "op": "gte",
          "left": { "kind": "var", "name": "acorn_count" },
          "right": { "kind": "literal", "value": 10 }
        },
        "then": { "kind": "literal", "value": "충분하다" },
        "else": { "kind": "literal", "value": "부족하다" }
      }
    }
  ]
}
```

## 4. CLI

바로 실행:

```bash
fable run examples/honest_scale/input.fable
```

Python 생성:

```bash
fable build examples/honest_scale/input.fable --target python
```

IR 출력:

```bash
fable emit-ir examples/honest_scale/input.fable
```

Python 출력:

```bash
fable emit-python examples/honest_scale/input.fable
```

Native packaging은 이후 작업이다.

```bash
fable build examples/honest_scale/input.fable --target native
```

현재는 명시적으로 미구현 오류를 낸다.

## 5. 구현 단계

1. Fable IR 재설계
2. IR validator 재작성
3. Python code generator 추가
4. `build --target python` 구현
5. `run` 구현
6. LLM prompt를 일반 IR 기준으로 재작성
7. 생성 예제 세트 갱신
8. C 백엔드 제거
9. 테스트 갱신
10. 문서 갱신

## 6. 테스트 기준

```bash
python3 -m unittest discover -s tests
```

검증 항목:

- IR schema
- IR validator
- Python generator
- `build`
- `run`
- fake LLM parser
- setup/doctor
- 빈 입력과 의미 없는 입력 처리 프롬프트
- 생성 예제 전체의 IR -> Python 일치성
- 생성 예제 전체의 stdin/stdout 실행 결과
