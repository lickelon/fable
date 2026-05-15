def main():
    first_fruit = int(input())
    second_fruit = int(input())
    third_fruit = int(input())
    first_largest = (second_fruit if (second_fruit > first_fruit) else first_fruit)
    largest_fruit = (third_fruit if (third_fruit > first_largest) else first_largest)
    print(largest_fruit)


if __name__ == "__main__":
    main()
