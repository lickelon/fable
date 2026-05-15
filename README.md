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

## 실행

Fable 파일을 Python으로 변환한 뒤 바로 실행한다.

```bash
fable run examples/input/honest_scale.fable
```

Python 파일만 생성한다.

```bash
fable build examples/input/honest_scale.fable --target python
```

IR을 확인한다.

```bash
fable emit-ir examples/input/honest_scale.fable
```

Python 코드를 표준 출력으로 확인한다.

```bash
fable emit-python examples/input/honest_scale.fable
```

## 기본 LLM

기본 provider는 `transformers`이고 CPU에서 모델을 로드한다.

모델은 다음 순서로 결정된다.

1. `--model-path`
2. `--model`
3. `FABLE_MODEL`
4. `~/.fable/config.json`

Ollama provider도 보조로 사용할 수 있다.

```bash
fable emit-ir examples/input/magic_box.fable \
  --provider ollama \
  --model <ollama-model>
```

## 예제

- 입력: [examples/input/magic_box.fable](examples/input/magic_box.fable)
- 입력: [examples/input/honest_scale.fable](examples/input/honest_scale.fable)
- 생성 IR: [examples/generated/magic_box.ir.json](examples/generated/magic_box.ir.json)
- 생성 Python: [examples/generated/magic_box.py](examples/generated/magic_box.py)
- 생성 IR: [examples/generated/honest_scale.ir.json](examples/generated/honest_scale.ir.json)
- 생성 Python: [examples/generated/honest_scale.py](examples/generated/honest_scale.py)

## 테스트

```bash
python3 -m unittest discover -s tests
```
