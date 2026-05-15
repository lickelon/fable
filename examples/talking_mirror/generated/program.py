def main():
    guest_name = input()
    mirror_message = ('어서 와, Alice' if (guest_name == 'Alice') else ('오랜만이야, Bob' if (guest_name == 'Bob') else '나는 너를 아직 모른다'))
    print(mirror_message)


if __name__ == "__main__":
    main()
