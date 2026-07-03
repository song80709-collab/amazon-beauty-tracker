import argparse
import csv
import datetime
import logging
from pathlib import Path

import requests
from bs4 import BeautifulSoup

DEFAULT_URL = "https://www.amazon.com/Best-Sellers-Beauty/zgbs/beauty"
DEFAULT_OUTPUT = "amazon_beauty_bestsellers.csv"
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0.0.0 Safari/537.36"
)
HEADERS = {
    "User-Agent": USER_AGENT,
    "Accept-Language": "en-US,en;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
}


def fetch_html(url: str, timeout: int = 15) -> str:
    session = requests.Session()
    session.headers.update(HEADERS)
    response = session.get(url, timeout=timeout)
    response.raise_for_status()
    return response.text


def parse_bestsellers(html: str) -> list[dict[str, str]]:
    soup = BeautifulSoup(html, "html.parser")
    rows = []

    list_items = soup.select("ol#zg-ordered-list li, div.zg-grid-general-faceout")
    if not list_items:
        list_items = soup.select("div[data-asin]")

    for item in list_items:
        rank_el = item.select_one("span.zg-badge-text, span.a-list-item")
        title_el = item.select_one("div.p13n-sc-truncate, a.a-link-normal > div, .p13n-sc-truncated, img")
        link_el = item.select_one("a.a-link-normal")
        price_el = item.select_one("span.p13n-sc-price, span.a-color-price")
        rating_el = item.select_one("i.a-icon-star span.a-icon-alt")
        reviews_el = item.select_one("a.a-size-small.a-link-normal")

        rank = rank_el.get_text(strip=True) if rank_el else ""
        title = ""
        if title_el:
            if title_el.name == "img":
                title = title_el.get("alt", "").strip()
            else:
                title = title_el.get_text(separator=" ", strip=True)

        product_url = ""
        asin = ""
        if link_el and link_el.get("href"):
            href = link_el["href"].strip()
            if href.startswith("/"):
                product_url = "https://www.amazon.com" + href
            else:
                product_url = href
            asin = item.get("data-asin", "") or extract_asin_from_url(product_url)

        price = price_el.get_text(strip=True) if price_el else ""
        rating = rating_el.get_text(strip=True) if rating_el else ""
        reviews = reviews_el.get_text(strip=True) if reviews_el else ""

        if not title and not asin:
            continue

        rows.append(
            {
                "rank": rank,
                "title": title,
                "asin": asin,
                "url": product_url,
                "price": price,
                "rating": rating,
                "reviews": reviews,
            }
        )

    return rows


def extract_asin_from_url(url: str) -> str:
    parts = url.split("/")
    if "dp" in parts:
        index = parts.index("dp")
        if index + 1 < len(parts):
            return parts[index + 1].split("?")[0]
    for part in parts:
        if len(part) == 10 and part.isalnum():
            return part
    return ""


def write_csv(rows: list[dict[str, str]], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    file_exists = output_path.exists()
    fieldnames = ["scrape_date", "rank", "title", "asin", "url", "price", "rating", "reviews"]

    with output_path.open("a", newline="", encoding="utf-8") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        if not file_exists:
            writer.writeheader()
        today = datetime.date.today().isoformat()
        for row in rows:
            writer.writerow({"scrape_date": today, **row})


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Amazon Beauty bestseller rank scraper that appends daily results to a CSV file."
    )
    parser.add_argument(
        "--url",
        default=DEFAULT_URL,
        help="Amazon bestseller URL to scrape. Default is the Beauty best sellers page.",
    )
    parser.add_argument(
        "--output",
        default=DEFAULT_OUTPUT,
        help="CSV output file path. Default is amazon_beauty_bestsellers.csv.",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable detailed log output.",
    )
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )

    logging.info("Starting Amazon beauty bestseller scraper")
    logging.info(f"Fetching page: {args.url}")

    try:
        html = fetch_html(args.url)
    except Exception as exc:
        logging.error(f"Failed to fetch Amazon page: {exc}")
        return

    rows = parse_bestsellers(html)
    logging.info(f"Parsed {len(rows)} bestseller rows")

    if not rows:
        logging.warning("No bestseller rows were found. HTML structure may have changed.")
        return

    output_path = Path(args.output)
    write_csv(rows, output_path)
    logging.info(f"Saved results to {output_path.resolve()}")


if __name__ == "__main__":
    main()
