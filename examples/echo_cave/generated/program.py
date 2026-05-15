def main():
    echo_text = input()
    echo_count = int(input())
    for _ in range(echo_count):
        print(echo_text, end='')
    print('')


if __name__ == "__main__":
    main()
