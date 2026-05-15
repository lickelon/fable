# Fable

Fable은 소설처럼 작성된 자연어 텍스트를 프로그램으로 해석하는 비결정적 프로그래밍 언어 및 컴파일러 프로젝트다.

핵심 파이프라인은 다음과 같다.

```text
소설형 DSL
  -> 의미 파서
  -> IR(JSON)
  -> 검증기
  -> C 코드 생성기
  -> gcc/clang
  -> 실행 파일
```

LLM은 C 코드를 직접 생성하지 않는다. LLM은 소설형 DSL을 IR로 변환하는 의미 파서 역할만 맡고, IR 이후의 검증과 C 코드 생성은 결정적으로 처리한다.

## MVP 목표

첫 목표는 `마법의 상자` 예제 입력을 컴파일해 예제 생성 산출물과 같은 결과를 만드는 것이다.

지원 범위는 다음으로 제한한다.

- 숫자 입력
- 문자열 입력
- 숫자 두 배 연산
- 문자열 두 번 반복
- 결과 기억
- 문자열을 숫자 횟수만큼 출력
- C 코드 생성
- 실행 파일 생성

## 구현 방향

기본 파서는 로컬 LLM 파서다.

규칙 기반 파서는 기준 예제와 테스트를 재현하기 위한 보조 파서로 유지한다.

```text
1단계: 규칙 기반 파서로 MVP 기준 고정
2단계: IR 검증과 C 생성기 고정
3단계: CLI와 빌드 파이프라인 추가
4단계: 로컬 LLM 파서를 기본값으로 연결
5단계: strict / creative / chaos 모드 도입
```

## 실행

설치:

```bash
python3 -m pip install -e .
fable setup
fable doctor
```

기본 LLM 파서:

```bash
fable emit-ir examples/input/magic_box.fable --model-path models/local-small
```

`fable setup`은 기본 모델을 `~/.fable/models/default`에 저장하고 `~/.fable/config.json`을 만든다. 이후에는 모델 옵션 없이 기본 모델을 사용한다.

```bash
fable emit-ir examples/input/magic_box.fable
```

기본 LLM 파서는 `transformers`로 CPU에서 직접 모델을 로드한다.

필요 조건:

- `python3 -m pip install -e .`로 LLM 의존성이 설치되어 있어야 한다.
- `fable setup`으로 기본 모델과 설정이 준비되어 있어야 한다.
- 모델명은 `--model`, `--model-path`, 또는 `FABLE_MODEL`로 전달한다.

로컬 모델 경로 사용:

```bash
fable emit-ir examples/input/magic_box.fable --model-path models/local-small
```

Hugging Face 캐시 사용:

```bash
fable emit-ir examples/input/magic_box.fable --model Qwen/Qwen2.5-Coder-0.5B-Instruct
```

캐시에 없는 모델을 내려받아야 한다면 명시적으로 허용한다.

```bash
fable emit-ir examples/input/magic_box.fable \
  --model Qwen/Qwen2.5-Coder-0.5B-Instruct \
  --allow-download
```

Ollama provider도 보조로 사용할 수 있다.

```bash
fable emit-ir examples/input/magic_box.fable \
  --provider ollama \
  --model <ollama-model>
```

규칙 기반 파서:

```bash
fable emit-ir examples/input/magic_box.fable --parser rule
```

## 문서

- [구현 계획](docs/implementation_plan.md)
- [마법의 상자 예시](docs/magic_box_example.md)

## 예제

- 예제 입력: [examples/input/magic_box.fable](examples/input/magic_box.fable)
- 예제 생성 IR: [examples/generated/magic_box.ir.json](examples/generated/magic_box.ir.json)
- 예제 생성 C: [examples/generated/magic_box.c](examples/generated/magic_box.c)
- 예제 실행 출력: [examples/generated/magic_box.output.txt](examples/generated/magic_box.output.txt)
- 예제 해석 로그: [examples/generated/magic_box.log](examples/generated/magic_box.log)
