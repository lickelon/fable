def main():
    lantern_number = int(input())
    lantern_message = ('짝수' if ((lantern_number % 2) == 0) else '홀수')
    print(lantern_message)


if __name__ == "__main__":
    main()
