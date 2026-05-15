# Fable

Fable은 소설처럼 작성한 이야기를 LLM이 의미 구조로 해석하고, 이를 실행 가능한 Python 코드로 변환하는 비결정적 프로그래밍 언어다.

기본 파이프라인은 다음과 같다.

```text
.fable source
  -> Local LLM parser
  -> Fable IR
  -> IR validator
  -> Python code generator
  -> Python execution
```

LLM은 Python 코드를 직접 만들지 않는다. LLM은 소설형 DSL을 Fable IR로 변환하고, 이후 검증과 Python 코드 생성은 deterministic하게 처리한다.

## 설치

```bash
python3 -m pip install -e .
fable setup
fable doctor
```

`fable setup`은 기본 모델을 `~/.fable/models/default`에 저장하고 `~/.fable/config.json`을 만든다.

인터랙티브하게 기본 실행 옵션을 설정한다.

```bash
fable config
```

현재 설정을 확인한다.

```bash
fable config --show
```

## 실행

Fable 파일을 Python으로 변환한 뒤 바로 실행한다.

```bash
fable run examples/honest_scale/input.fable
```

Python 파일만 생성한다.

```bash
fable build examples/honest_scale/input.fable --target python
```

IR을 확인한다.

```bash
fable emit-ir examples/honest_scale/input.fable
```

Python 코드를 표준 출력으로 확인한다.

```bash
fable emit-python examples/honest_scale/input.fable
```

## 기본 LLM

기본 provider는 `transformers`이고 CPU에서 모델을 로드한다. 기본 모델 표기는 `default`이며, `fable config`에서 `tiny`, `default`, `stable` 중 선택할 수 있다.

모델은 다음 순서로 결정된다.

1. `--model-path`
2. `--model`
3. `FABLE_MODEL`
4. `~/.fable/config.json`

아래 옵션은 명령마다 매번 넘기지 않아도 `fable config`에 저장된 값을 기본값으로 사용한다.

```text
provider, model, model_path, endpoint, temperature, seed,
max_new_tokens, threads, allow_download
```

Ollama provider도 보조로 사용할 수 있다.

```bash
fable emit-ir examples/magic_box/input.fable \
  --provider ollama \
  --model <ollama-model>
```

## 예제

예제는 [examples](examples)에 예제별 폴더로 정리되어 있다.

각 예제는 같은 이름으로 다음 파일을 가진다.

- `examples/<name>/input.fable`
- `examples/<name>/generated/ir.json`
- `examples/<name>/generated/program.py`
- `examples/<name>/generated/stdin.txt`
- `examples/<name>/generated/output.txt`
- `examples/<name>/generated/log.txt`

포함된 예제:

- `magic_box`: 숫자 두 배, 문자열 두 번 반복, 반복 출력
- `honest_scale`: 정수 비교, 조건 문자열, 반복 출력
- `lost_key`: 정수 equality 조건
- `talking_mirror`: 문자열 equality 조건과 중첩 분기
- `stone_counter`: 반복문과 정수 누적
- `smallest_apple`: 두 정수 비교와 최솟값 선택
- `echo_cave`: 문자열과 횟수 입력 후 반복 출력
- `even_lantern`: 나머지 연산으로 짝수/홀수 판별
- `sum_well`: 세 정수 입력과 누적합
- `countdown_bell`: while 반복과 감소
- `market_list`: 세 정수 중 최댓값 선택

## 테스트

```bash
python3 -m unittest discover -s tests
```
