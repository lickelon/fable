def main():
    first_weight = int(input())
    second_weight = int(input())
    smallest_weight = (first_weight if (first_weight < second_weight) else second_weight)
    print(smallest_weight)


if __name__ == "__main__":
    main()
