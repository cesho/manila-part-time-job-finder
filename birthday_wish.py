
import time
import os
import random

# ANSI colors
COLORS = [
    "\033[91m",  # Red
    "\033[93m",  # Yellow
    "\033[92m",  # Green
    "\033[96m",  # Cyan
    "\033[95m",  # Magenta
]
RESET = "\033[0m"

def clear():
    os.system("cls" if os.name == "nt" else "clear")

def type_text(text, delay=0.05):
    for char in text:
        print(char, end="", flush=True)
        time.sleep(delay)
    print()

def birthday_wish(name):
    clear()

    print("\n" * 2)

    # Birthday balloons
    balloons = "  🎈     🎈       🎈      🎈"
    print(balloons.center(65))
    time.sleep(1)

    # Birthday message
    message = f"HAPPY BIRTHDAY, {name.upper()}!"

    for char in message:
        color = random.choice(COLORS)
        print(color + char + RESET, end="", flush=True)
        time.sleep(0.12)

    print("\n")
    time.sleep(0.5)

    # Birthday cake
    cake = [
        "          i i i i i",
        "         |:H:A:P:P:Y:|",
        "       __|___________|__",
        "      |~~~~~~~~~~~~~~~~~|",
        "      |   BIRTHDAY!     |",
        "      |_________________|",
        "         \\_________/",
        "          \\_______/",
    ]

    for line in cake:
        print(COLORS[random.randint(0, 4)] + line + RESET)
        time.sleep(0.3)

    print("\n")

    # Birthday wishes
    wishes = [
        f"Dear {name},",
        "May your life be filled with happiness,",
        "success, laughter, and endless adventures!",
        "May all your dreams come true!",
        "Keep smiling and shining! ✨",
        "I am glad to have you in my life, and I wish you all the best on your special day!",
    ]

    for wish in wishes:
        color = random.choice(COLORS)
        type_text(color + wish + RESET, 0.04)
        time.sleep(0.5)

    print("\n")

    # Confetti
    for _ in range(3):
        print("  🎉  🎊  ✨  🎈  🎂  🎉  🎊")
        time.sleep(0.4)

    print("\n" + "💖 HAVE AN AMAZING DAY! 💖".center(55))
    print("\n")


if __name__ == "__main__":
    birthday_wish("Jillllyyyyyyyyyyy")