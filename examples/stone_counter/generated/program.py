def main():
    stone_goal = int(input())
    stone_count = 0
    for _ in range(stone_goal):
        stone_count = (stone_count + 1)
    print(stone_count)


if __name__ == "__main__":
    main()
