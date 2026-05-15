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
