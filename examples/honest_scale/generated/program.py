def main():
    acorn_count = int(input())
    scale_message = ('충분하다' if (acorn_count >= 10) else '부족하다')
    for _ in range(acorn_count):
        print(scale_message, end='')
    print('')


if __name__ == "__main__":
    main()
