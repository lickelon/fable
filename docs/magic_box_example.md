# 마법의 상자 예제

이 문서는 Fable의 Python 타겟 기준 예제를 정리한다.

## 예제 입력

- [examples/magic_box/input.fable](../examples/magic_box/input.fable)

## 생성 산출물

| 산출물 | 파일 |
| --- | --- |
| IR JSON | [examples/magic_box/generated/ir.json](../examples/magic_box/generated/ir.json) |
| Python 코드 | [examples/magic_box/generated/program.py](../examples/magic_box/generated/program.py) |
| 실행 입력 | [examples/magic_box/generated/stdin.txt](../examples/magic_box/generated/stdin.txt) |
| 실행 출력 | [examples/magic_box/generated/output.txt](../examples/magic_box/generated/output.txt) |
| 해석 로그 | [examples/magic_box/generated/log.txt](../examples/magic_box/generated/log.txt) |

## 실행

```bash
fable run examples/magic_box/input.fable
```

## 기준 Python

```python
def main():
    num_in = int(input())
    str_in = input()
    num_out = (num_in * 2)
    str_out = (str_in * 2)
    for _ in range(num_out):
        print(str_out, end='')
    print('')


if __name__ == "__main__":
    main()
```

## 실행 예시

입력:

```text
3
hi
```

출력:

```text
hihihihihihihihihihihihi
```
