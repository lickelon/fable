# Fable 구현 계획

## 1. 목표

Fable은 소설처럼 작성한 자연어 프로그램을 LLM이 Fable IR로 해석하고, 이를 Python 코드로 변환해 실행하는 언어다.

현재 목표 구조:

```text
.fable source
  -> Local LLM parser
  -> Fable IR
  -> IR validator
  -> Python code generator
  -> Python execution
```

LLM은 Python 코드를 직접 생성하지 않는다. LLM은 IR JSON까지만 만들고, 검증과 Python 생성은 deterministic하게 처리한다.

## 2. 현재 구현 상태

완료된 항목:

- C 백엔드 제거
- Python code generator 추가
- `fable run`
- `fable build --target python`
- `fable emit-ir`
- `fable emit-python`
- `fable emit-log`
- `fable build-ir`
- `fable help`
- `fable config`
- `fable setup --model-size tiny|default|stable`
- 예제별 폴더 구조
- 생성 예제 전체 테스트
- local transformers provider
- ollama provider 보조 지원

모델 프로필:

```text
tiny    -> Qwen/Qwen2.5-Coder-0.5B-Instruct
default -> Qwen/Qwen2.5-Coder-1.5B-Instruct
stable  -> Qwen/Qwen2.5-Coder-3B-Instruct
```

기본 프로필은 `default`다.

## 3. Flat IR v0

현재 IR 최상위 구조:

```json
{
  "program": []
}
```

최상위 `program` 값은 statement 객체 배열이다.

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

`print.end`는 선택 필드다.

```json
{ "kind": "print", "value": { "kind": "var", "name": "message" } }
```

```json
{ "kind": "print", "value": { "kind": "var", "name": "message" }, "end": "" }
```

`end`가 없으면 줄바꿈을 출력한다. 같은 줄에 이어 출력해야 할 때만 `end: ""`를 사용한다.

## 4. 현재 제한

현재 IR에는 함수가 없다.

금지 IR:

- `function`
- `call`
- `return`
- `tool`
- `class`

도구, 사물, 인물의 성질이 뒤에서 사용되면 현재 v0에서는 함수로 만들지 않고 `program` 안의 statement/expression으로 직접 펼친다.

예:

```text
정직한 저울은 수가 10 이상이면 "충분하다"라고 말했다.
그보다 작으면 "부족하다"라고 말했다.
```

현재 flat IR에서는 `assign + if + gte`로 표현한다.

## 5. 프롬프트 개선 계획

현재 프롬프트는 few-shot 예제를 넣지 않고 schema, 타입 규칙, 해석 규칙, 금지 규칙만 제공한다.

확인된 문제:

- countdown 예제에 `짝수/홀수` 로직이 섞임
- 원문에 없는 입력이 추가됨
- 예제 변수명과 구조를 복사함

적용된 개선 방향:

1. 기본 IR parser 프롬프트에서 positive few-shot 예제를 제거한다.
2. 프롬프트는 schema, 타입 규칙, 해석 규칙, 금지 규칙 중심으로 둔다.
3. 예제는 프롬프트가 아니라 테스트셋으로만 관리한다.

프롬프트에 남길 핵심 규칙:

- 원문에 없는 입력을 만들지 않는다.
- 원문에 없는 출력문을 만들지 않는다.
- 원문에 없는 반복을 만들지 않는다.
- 같은 입력 대상을 다시 언급하면 새 `input`을 만들지 않고 기존 `var`를 참조한다.
- 서로 다른 입력 사건이면 서로 다른 변수명을 사용한다.
- `"첫 번째 숫자"`, `"두 번째 숫자"`는 서로 다른 입력이다.
- 단순히 `"만약 ~라면"`은 `while`이 아니라 `if expression`으로 표현한다.
- `"동안"`, `"계속"`, `"0이 되기 전까지"`, `"하나씩 줄어들며 반복"`처럼 반복 근거가 있을 때만 `while`을 사용한다.
- `"반복해서 말했다/외쳤다/알렸다"`는 `repeat + print`로 표현한다.
- `"반복된 문자열을 기억했다"`는 `assign + binary mul`로 표현한다.
- 참조 대상이 없거나 타입이 맞지 않는 statement는 만들지 않는다.
- 예제 변수명처럼 보이는 `number`, `text`, `count`, `message`를 습관적으로 쓰지 않는다.

## 6. 예제 운영 계획

프롬프트용 미니 예제와 예제 선택 LLM은 사용하지 않는다.

예제는 다음 목적에만 사용한다.

- 회귀 테스트
- generated IR 기준값
- generated Python 기준값
- stdin/stdout 실행 검증
- 문서화된 사용 예시

LLM parser 프롬프트에는 예제 IR을 넣지 않는다. 프롬프트는 규칙만 제공하고, 예제는 모델 출력 품질을 검증하는 테스트셋으로만 둔다.

## 7. 예제 구조

현재 예제 구조:

```text
examples/
  <name>/
    input.fable
    generated/
      ir.json
      program.py
      stdin.txt
      output.txt
      log.txt
```

포함 예제:

- `magic_box`
- `honest_scale`
- `lost_key`
- `talking_mirror`
- `stone_counter`
- `smallest_apple`
- `echo_cave`
- `even_lantern`
- `sum_well`
- `countdown_bell`
- `market_list`

## 8. CLI 계획

현재 지원:

```bash
fable help
fable config
fable config --show
fable setup
fable doctor
fable emit-ir examples/honest_scale/input.fable
fable emit-python examples/honest_scale/input.fable
fable build-ir examples/countdown_bell/generated/ir.json
fable build examples/honest_scale/input.fable --target python
fable run examples/honest_scale/input.fable
```

`build`와 `run`은 진행상황을 stderr에 출력한다. 생성 파일 경로와 프로그램 stdout은 기존 동작을 유지한다.

추가 고려:

```bash
fable repair-ir file.fable
```

`build-ir`은 LLM을 거치지 않고 기준 IR에서 Python을 생성하는 디버깅용 명령이다.

## 9. 테스트 기준

기본 테스트:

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
- `build-ir`
- setup/doctor/config
- 빈 입력과 의미 없는 입력 처리
- 생성 예제 전체의 IR -> Python 일치성
- 생성 예제 전체의 stdin/stdout 실행 결과

추가 테스트:

- few-shot 제거 후 프롬프트에 예제 IR이 없는지 확인
- non-empty source에서 empty IR이 나오면 warning이 남는지 확인
- IR 파일에서 직접 Python을 생성하는지 확인

## 10. 로드맵

### v0: Flat IR 안정화

목표:

```text
.fable -> flat IR -> validate -> Python -> run
```

작업:

1. positive few-shot 제거
2. prompt rule 강화
3. prompt file 분리
4. 테스트셋 기준 강화
5. `build-ir` 유지 및 사용성 개선
6. IR repair 프롬프트 검토

### v1: Pure Tool Function IR

함수형 IR은 v1로 미룬다.

추천 구조:

```json
{
  "program": {
    "functions": [],
    "main": []
  }
}
```

추가 IR:

- `function`
- `return`
- `call`

초기 제한:

- 순수 도구 함수만 허용
- 함수 내부 `input` 금지
- 함수 내부 `print` 금지
- 함수 내부 상태 변경 금지
- 재귀 금지
- 중첩 함수 금지

함수는 이야기 속 도구/사물/존재의 성질을 표현하는 용도로만 사용한다.
