"""Module 0, Day 1: count the tokens in different kinds of text."""
from pathlib import Path

from anthropic import Anthropic
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")
MODEL = "claude-sonnet-5-5"

SAMPLES = {
    "English": "The organization must protect information stored on portable devices.",
    "Hebrew": "הארגון חייב להגן על מידע המאוחסן בהתקנים ניידים.",
    "Control IDs": "AC-2(4), AC-3, AU-6(10), 03.13.08, 03.08.07, SC-13",
}


def main():
    client = Anthropic()

    def count(text: str) -> int:
        return client.messages.count_tokens(
            model=MODEL, messages=[{"role": "user", "content": text}]
        ).input_tokens

    overhead = count("a") - 1  # every message carries a few fixed tokens
    print(f"{'Text':<12} {'Chars':>5} {'Tokens':>6} {'Chars/token':>11}")
    for name, text in SAMPLES.items():
        tokens = count(text) - overhead
        print(f"{name:<12} {len(text):>5} {tokens:>6} {len(text) / tokens:>11.1f}")


if __name__ == "__main__":
    main()
