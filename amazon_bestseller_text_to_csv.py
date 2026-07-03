# -*- coding: utf-8 -*-
import argparse
import csv
import re
import sys
from pathlib import Path

RANK_PATTERN = re.compile(r"\[(\d+)\s*위\]|\[(\d+)\]")
RATING_PATTERN = re.compile(r"([0-9]+(?:\.[0-9]+)?)")
REVIEWS_PATTERN = re.compile(r"([0-9][0-9,]*)")
PRICE_PATTERN = re.compile(r"([A-Z]{2,3}|[₩$€¥]|KRW|USD|EUR|JPY)?\s*([0-9][0-9,]*)(?:\.\d+)?")
SEPARATOR_PATTERN = re.compile(r"^[-=]{3,}$")


def split_blocks(text: str) -> list[list[str]]:
    lines = [line.strip() for line in text.splitlines()]
    blocks = []
    current = []

    for line in lines:
        if not line:
            continue
        if SEPARATOR_PATTERN.match(line):
            if current:
                blocks.append(current)
                current = []
            continue
        current.append(line)

    if current:
        blocks.append(current)

    return blocks


def parse_block(block: list[str]) -> dict[str, str] | None:
    if not block:
        return None

    rank = ""
    title = ""
    rating = ""
    reviews = ""
    price = ""

    first = block[0]
    rank_match = RANK_PATTERN.search(first)
    if rank_match:
        rank = rank_match.group(1) or rank_match.group(2) or ""
        remainder = first[rank_match.end():].strip()
        if remainder:
            title = remainder
    else:
        if first.isdigit():
            rank = first

    candidates = block[1:] if rank else block

    for item in candidates:
        if not title:
            if not RATING_PATTERN.search(item) or "별" not in item and "out of 5" not in item.lower():
                title = item
                continue

        if not rating and ("별" in item or "out of 5" in item.lower()):
            rating_match = RATING_PATTERN.search(item)
            if rating_match:
                rating = rating_match.group(1)
                continue

        if not reviews and any(keyword in item.lower() for keyword in ["리뷰", "후기", "reviews", "review"]):
            reviews_match = REVIEWS_PATTERN.search(item)
            if reviews_match:
                reviews = reviews_match.group(1).replace(",", "")
                continue

        if not price and ("krw" in item.lower() or "$" in item or "€" in item or "¥" in item or item.startswith("USD") or item.startswith("EUR") or item.startswith("JPY")):
            price_match = PRICE_PATTERN.search(item)
            if price_match:
                currency = price_match.group(1) or ""
                amount = price_match.group(2)
                price = f"{currency} {amount}".strip()
                continue

    if not title and candidates:
        title = candidates[0]

    if not title:
        return None

    return {
        "rank": rank,
        "title": title,
        "rating": rating,
        "reviews": reviews,
        "price": price,
    }


def parse_text(text: str) -> list[dict[str, str]]:
    blocks = split_blocks(text)
    rows = []

    for block in blocks:
        record = parse_block(block)
        if record:
            rows.append(record)

    return rows


def read_input(input_path: Path | None) -> str:
    if input_path:
        return input_path.read_text(encoding="utf-8")

    if sys.stdin.isatty():
        print("Paste the bestseller text, then press Ctrl+Z (Windows) or Ctrl+D (Unix) and Enter:")
    return sys.stdin.read()


def write_csv(rows: list[dict[str, str]], output_path: Path, append: bool) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = ["rank", "title", "rating", "reviews", "price"]
    mode = "a" if append else "w"

    with output_path.open(mode, newline="", encoding="utf-8-sig") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        if not append or output_path.stat().st_size == 0:
            writer.writeheader()
        for row in rows:
            writer.writerow(row)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Convert pasted Amazon bestseller text into a CSV file."
    )
    parser.add_argument(
        "--input",
        type=Path,
        help="Optional input text file. If omitted, reads pasted text from stdin.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("amazon_bestseller_parsed.csv"),
        help="CSV output file path. Default is amazon_bestseller_parsed.csv.",
    )
    parser.add_argument(
        "--append",
        action="store_true",
        help="Append to output CSV instead of overwriting.",
    )
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    text = read_input(args.input)
    rows = parse_text(text)

    if not rows:
        print("No bestseller records were found. 입력 형식을 확인하세요.")
        return

    write_csv(rows, args.output, args.append)
    print(f"Parsed {len(rows)} rows and saved to {args.output}")


if __name__ == "__main__":
    main()
