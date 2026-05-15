def main():
    key_number = int(input())
    door_message = ('문이 열렸다' if (key_number == 42) else '문은 굳게 닫혀 있다')
    print(door_message)


if __name__ == "__main__":
    main()
