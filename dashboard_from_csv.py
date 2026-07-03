import argparse
import csv
import html
import re
from pathlib import Path


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        return [row for row in reader]


def sanitize_title(title: str) -> str:
    if not title:
        return ""
    title = title.strip()
    title = re.sub(r'^(?:➡️|🔺|🔻|🔶)\s*', "", title)
    title = re.sub(r'^(?:유지|상승|하락|신규)\s*', "", title)
    return title.strip()


def normalize_title(title: str) -> str:
    return sanitize_title(title).lower()


KNOWN_BRANDS = [
    "Mrs. Meyer's Clean Day",
    "Clean Skin Club",
    "Amazon Basics",
    "The Ordinary",
    "Blue Lizard",
    "Mighty Patch",
    "Neutrogena",
    "Maybelline",
    "EltaMD",
]


def extract_brand(title: str) -> str:
    title = sanitize_title(title)
    lower_title = title.lower()
    for brand in sorted(KNOWN_BRANDS, key=len, reverse=True):
        if lower_title.startswith(brand.lower() + " ") or lower_title == brand.lower():
            return brand

    words = title.split()
    if not words:
        return "Unknown"
    first = words[0].strip("'\"“”‘’.,()[]{}")
    return first or "Unknown"


def parse_rank(value: str) -> int:
    try:
        return int(value)
    except (ValueError, TypeError):
        return 9999


def render_stars(rating_value: str) -> str:
    try:
        rating = float(rating_value)
    except (ValueError, TypeError):
        rating = 0.0

    full_stars = int(rating)
    half_star = rating - full_stars >= 0.5
    stars = ""
    for _ in range(full_stars):
        stars += "<span class=\"star filled\">★</span>"
    if half_star and full_stars < 5:
        stars += "<span class=\"star half\">★</span>"
    for _ in range(5 - full_stars - (1 if half_star else 0)):
        stars += "<span class=\"star empty\">★</span>"
    return f"<span class=\"rating-stars\">{stars}</span> <span class=\"rating-text\">{rating_value}</span>"


def compute_change(today: dict[str, str], previous_map: dict[str, int]) -> tuple[str, str, str]:
    title_key = normalize_title(today.get("title", ""))
    today_rank = parse_rank(today.get("rank", ""))
    if title_key not in previous_map:
        return "🔶", "new", "신규"

    prev_rank = previous_map[title_key]
    if prev_rank == today_rank:
        return "➡️", "same", "유지"
    if today_rank < prev_rank:
        return "🔺", "up", "상승"
    return "🔻", "down", "하락"


def truncate_title(title: str, limit: int = 40) -> str:
    title = sanitize_title(title)
    if len(title) <= limit:
        return title
    truncated = title[:limit].rstrip()
    if len(truncated) < len(title) and not truncated.endswith("..."):
        truncated = truncated.rstrip(".,;:?!")
        return truncated + "..."
    return truncated


def build_html(rows: list[dict[str, str]], output_path: Path) -> None:
    brands = sorted({row["brand"] for row in rows if row["brand"]})
    brand_buttons = "".join(
        f"<button class=\"filter-button\" data-brand=\"{html.escape(brand)}\">{html.escape(brand)}</button>"
        for brand in brands
    )

    table_rows = []
    for row in rows:
        table_rows.append(
            "<tr data-brand=\"{brand}\">"
            "<td>{rank}</td>"
            "<td class=\"change {change_class}\">{change_icon}<span class=\"change-label\">{change_label}</span></td>"
            "<td>{title}</td>"
            "<td>{brand}</td>"
            "<td>{rating}</td>"
            "<td>{reviews}</td>"
            "<td>{price}</td>"
            "</tr>".format(
                rank=html.escape(row.get("rank", "")),
                change_class=row["change_class"],
                change_icon=row["change_icon"],
                change_label=row["change_label"],
                title=html.escape(truncate_title(row.get("title", ""))),
                brand=html.escape(row.get("brand", "")),
                rating=row["rating_html"],
                reviews=html.escape(row.get("reviews", "")),
                price=html.escape(row.get("price", "")),
            )
        )

    html_content = HTML_TEMPLATE.replace("$BRAND_BUTTONS$", brand_buttons).replace(
        "$TABLE_ROWS$", "\n".join(table_rows)
    )
    with output_path.open("w", encoding="utf-8") as f:
        f.write(html_content)


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang=\"ko\">
<head>
    <meta charset=\"UTF-8\">
    <meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\">
    <title>Amazon Beauty Bestseller Dashboard</title>
    <style>
        :root {{
            background: #0f0f1a;
            color: #edf2f7;
            accent-color: #00d4ff;
        }}
        * {{ box-sizing: border-box; }}
        body {{ margin: 0; font-family: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; background: #0f0f1a; color: #edf2f7; }}
        .page {{ padding: 24px; max-width: 1440px; margin: 0 auto; }}
        .header {{ display: flex; flex-wrap: wrap; gap: 16px; align-items: center; justify-content: space-between; margin-bottom: 24px; }}
        .headline {{ font-size: 1.8rem; font-weight: 700; }}
        .subtitle {{ color: #a8b2d1; margin-top: 6px; }}
        .controls {{ display: flex; flex-wrap: wrap; gap: 12px; }}
        .search-input {{ width: 280px; padding: 12px 16px; border-radius: 14px; border: 1px solid #2f3452; background: #15172f; color: #edf2f7; }}
        .section {{ margin-bottom: 24px; }}
        .filters {{ display: flex; flex-wrap: wrap; gap: 10px; }}
        .filter-button, .filter-button.active {{ border: 1px solid #2f3452; background: #1a1a2e; color: #edf2f7; padding: 10px 16px; border-radius: 999px; cursor: pointer; transition: transform 0.15s ease, background 0.15s ease; }}
        .filter-button:hover {{ transform: translateY(-1px); background: rgba(0, 212, 255, 0.12); }}
        .filter-button.active {{ background: #00d4ff; color: #0f0f1a; border-color: #00b0d8; }}
        .stats-card {{ display: grid; grid-template-columns: repeat(4, minmax(160px, 1fr)); gap: 14px; margin-bottom: 24px; }}
        .card {{ background: #1a1a2e; border: 1px solid rgba(255,255,255,0.06); border-radius: 20px; padding: 22px; }}
        .card-title {{ font-size: 0.85rem; color: #8fbce6; margin-bottom: 10px; }}
        .card-value {{ font-size: 1.5rem; font-weight: 700; }}
        table {{ width: 100%; border-collapse: collapse; min-width: 760px; }}
        thead th {{ position: sticky; top: 0; background: rgba(26,26,46,0.98); border-bottom: 1px solid #2f3452; color: #edf2f7; padding: 14px 12px; text-align: left; font-size: 0.95rem; }}
        tbody tr {{ background: #1a1a2e; border-bottom: 1px solid #22253b; }}
        tbody tr:hover {{ background: #252746; }}
        td {{ padding: 14px 12px; vertical-align: middle; font-size: 0.95rem; color: #d7dce6; }}
        .change {{ display: inline-flex; align-items: center; gap: 6px; padding: 6px 10px; border-radius: 999px; font-weight: 700; }}
        .change.up {{ background: rgba(0, 255, 136, 0.12); color: #00ff88; }}
        .change.down {{ background: rgba(255, 71, 87, 0.12); color: #ff4757; }}
        .change.same {{ background: rgba(0, 212, 255, 0.12); color: #00d4ff; }}
        .change.new {{ background: rgba(255, 165, 2, 0.14); color: #ffa502; }}
        .rating-stars {{ display: inline-flex; gap: 2px; }}
        .star {{ font-size: 0.95rem; }}
        .star.filled {{ color: #00d4ff; }}
        .star.half {{ color: #00d4ff; opacity: 0.9; }}
        .star.empty {{ color: #2f3452; }}
        .rating-text {{ margin-left: 8px; color: #a8b2d1; font-size: 0.95rem; }}
        @media (max-width: 900px) {{
            .stats-card {{ grid-template-columns: repeat(2, minmax(140px, 1fr)); }}
        }}
        @media (max-width: 640px) {{
            .header, .controls {{ flex-direction: column; align-items: stretch; }}
            .search-input {{ width: 100%; }}
        }}
    </style>
</head>
<body>
    <div class=\"page\">
        <div class=\"header\">
            <div>
                <div class=\"headline\">Amazon Beauty Bestseller Dashboard</div>
                <div class=\"subtitle\">오늘 데이터와 이전 CSV를 비교하여 브랜드별 변동, 순위, 평점을 한눈에 확인하세요.</div>
            </div>
            <div class=\"controls\">
                <input id=\"searchInput\" class=\"search-input\" type=\"search\" placeholder=\"제품명 검색...\" />
                <button class=\"filter-button active\" data-brand=\"all\">All</button>
            </div>
        </div>

        <div class=\"section stats-card\">
            <div class=\"card\"><div class=\"card-title\">전체 제품</div><div class=\"card-value\">{total}</div></div>
            <div class=\"card\"><div class=\"card-title\">상승</div><div class=\"card-value\">{up}</div></div>
            <div class=\"card\"><div class=\"card-title\">하락</div><div class=\"card-value\">{down}</div></div>
            <div class=\"card\"><div class=\"card-title\">신규</div><div class=\"card-value\">{new}</div></div>
        </div>

        <div class=\"section filters\">
            $BRAND_BUTTONS$
        </div>

        <div class=\"section table-wrapper\">
            <table>
                <thead>
                    <tr>
                        <th>Rank</th>
                        <th>변동</th>
                        <th>제품명</th>
                        <th>브랜드</th>
                        <th>평점</th>
                        <th>리뷰</th>
                        <th>가격</th>
                    </tr>
                </thead>
                <tbody>
                    $TABLE_ROWS$
                </tbody>
            </table>
        </div>
    </div>
    <script>
        const searchInput = document.getElementById('searchInput');
        const buttons = Array.from(document.querySelectorAll('.filter-button'));
        const rows = Array.from(document.querySelectorAll('tbody tr'));

        function updateFilter() {
            const searchText = searchInput.value.trim().toLowerCase();
            const activeBrand = buttons.find(btn => btn.classList.contains('active')).dataset.brand;

            rows.forEach(row => {
                const title = row.cells[2].textContent.toLowerCase();
                const brand = row.dataset.brand.toLowerCase();

                const matchesSearch = !searchText || title.includes(searchText);
                const matchesBrand = activeBrand === 'all' || brand === activeBrand;

                row.style.display = matchesSearch && matchesBrand ? '' : 'none';
            });
        }

        buttons.forEach(button => {
            button.addEventListener('click', () => {
                buttons.forEach(btn => btn.classList.remove('active'));
                button.classList.add('active');
                updateFilter();
            });
        });

        searchInput.addEventListener('input', updateFilter);
        updateFilter();
    </script>
</body>
</html>
"""


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Generate a dark-mode dashboard HTML from today and previous bestseller CSV files."
    )
    parser.add_argument(
        "--today",
        type=Path,
        default=Path("parsed.csv"),
        help="Today's parsed CSV file path. Default is parsed.csv.",
    )
    parser.add_argument(
        "--previous",
        type=Path,
        required=True,
        help="Previous day's parsed CSV file path.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("dashboard.html"),
        help="Output HTML file path. Default is dashboard.html.",
    )
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    today_rows = read_csv(args.today)
    previous_rows = read_csv(args.previous)
    previous_map = {normalize_title(row.get('title', '')): parse_rank(row.get('rank', '')) for row in previous_rows}

    processed = []
    counts = {'up': 0, 'down': 0, 'same': 0, 'new': 0}

    for row in today_rows:
        brand = extract_brand(row.get('title', ''))
        change_icon, change_class, change_label = compute_change(row, previous_map)
        counts[change_class] += 1

        processed.append({
            'rank': row.get('rank', ''),
            'title': row.get('title', ''),
            'brand': brand,
            'rating_html': render_stars(row.get('rating', '')),
            'reviews': row.get('reviews', ''),
            'price': row.get('price', ''),
            'change_icon': change_icon,
            'change_class': change_class,
            'change_label': change_label,
        })

    counts['new'] = counts['new'] or 0

    html_body = HTML_TEMPLATE.replace('{total}', str(len(processed)))
    html_body = html_body.replace('{up}', str(counts['up']))
    html_body = html_body.replace('{down}', str(counts['down']))
    html_body = html_body.replace('{new}', str(counts['new']))

    brands = sorted({row['brand'] for row in processed if row['brand']})
    brand_buttons = ''.join(
        f'<button class="filter-button" data-brand="{html.escape(brand)}">{html.escape(brand)}</button>'
        for brand in brands
    )
    rows_html = []
    for row in processed:
        rows_html.append(
            f'<tr data-brand="{html.escape(row["brand"])}">'
            f'<td>{html.escape(row["rank"])}</td>'
            f'<td class="change {row["change_class"]}">{row["change_icon"]}<span class="change-label">{row["change_label"]}</span></td>'
            f'<td>{html.escape(row["title"])}</td>'
            f'<td>{html.escape(row["brand"])}</td>'
            f'<td>{row["rating_html"]}</td>'
            f'<td>{html.escape(row["reviews"])}</td>'
            f'<td>{html.escape(row["price"])}</td>'
            '</tr>'
        )

    html_body = html_body.replace('$BRAND_BUTTONS$', brand_buttons)
    html_body = html_body.replace('$TABLE_ROWS$', '\n'.join(rows_html))

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(html_body, encoding='utf-8')
    print(f'Dashboard saved to {args.output}')


if __name__ == '__main__':
    main()
