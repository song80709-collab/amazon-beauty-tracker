import csv
import re
from pathlib import Path

import streamlit as st

CSV_FILE = Path("parsed.csv")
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
    "Amazon Basics",
]


def sanitize_title(title: str) -> str:
    if not title:
        return ""
    title = title.strip()
    title = re.sub(r'^(?:➡️|🔺|🔻|🔶)\s*', "", title)
    title = re.sub(r'^(?:유지|상승|하락|신규)\s*', "", title)
    return title.strip()


def truncate_title(title: str, limit: int = 40) -> str:
    title = sanitize_title(title)
    if len(title) <= limit:
        return title
    truncated = title[:limit].rstrip()
    if len(truncated) < len(title):
        truncated = truncated.rstrip(".,;:?!")
        return truncated + "..."
    return truncated


def extract_brand(title: str) -> str:
    title = sanitize_title(title)
    title_lower = title.lower()
    for brand in sorted(KNOWN_BRANDS, key=len, reverse=True):
        if title_lower.startswith(brand.lower() + " ") or title_lower == brand.lower():
            return brand

    words = title.split()
    if not words:
        return "Unknown"
    first_word = words[0].strip("'\"“”‘’.,()[]{}")
    return first_word or "Unknown"


def rating_to_stars(rating_text: str) -> str:
    try:
        rating = float(rating_text)
    except (ValueError, TypeError):
        return ""

    stars = ""
    full = int(rating)
    half = rating - full >= 0.5
    stars += "★" * full
    if half and full < 5:
        stars += "☆"
    stars += "☆" * (5 - full - (1 if half else 0))
    return f"{stars} {rating_text}"


def load_data(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        st.error(f"CSV 파일을 찾을 수 없습니다: {path}")
        return []

    rows = []
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            title = sanitize_title(row.get("title", ""))
            brand = extract_brand(title)
            rows.append(
                {
                    "Rank": row.get("rank", ""),
                    "Product": truncate_title(title),
                    "Brand": brand,
                    "Rating": rating_to_stars(row.get("rating", "")),
                    "Reviews": row.get("reviews", ""),
                    "Price": row.get("price", ""),
                    "_full_title": title,
                }
            )
    return rows


def apply_filters(rows: list[dict[str, str]], brand: str, query: str) -> list[dict[str, str]]:
    filtered = rows
    if brand and brand != "All":
        filtered = [row for row in filtered if row["Brand"] == brand]
    if query:
        query_lower = query.strip().lower()
        filtered = [row for row in filtered if query_lower in row["_full_title"].lower()]
    return filtered


def render_dark_theme() -> None:
    st.markdown(
        """
        <style>
        .reportview-container, .main, .block-container, .stApp {
            background-color: #0f0f1a;
            color: #edf2f7;
        }
        .stButton>button {
            background-color: #2a2a4a;
            color: #edf2f7;
            border: 1px solid #3c3f5a;
            font-size: 0.95rem;
            padding: 0.85rem 1rem;
        }
        .stButton>button:hover,
        .stButton>button:focus,
        .stButton>button[aria-pressed="true"] {
            background-color: #00d4ff;
            color: #0f0f1a;
        }
        .stTextInput>div>div>input {
            background-color: #15172f;
            color: #edf2f7;
            border: 1px solid #4f5d7a;
        }
        .stTextInput>div>div>input::placeholder {
            color: #b2c7dd;
            opacity: 1;
        }
        .stDataFrame table {
            background-color: #1a1a2e;
            color: #edf2f7;
        }
        .stDataFrame table thead th {
            color: #ffffff;
            background-color: #15172f;
        }
        .stDataFrame table tbody td {
            color: #e8eef8;
            padding: 16px 14px;
            line-height: 1.6;
        }
        .stDataFrame td, .stDataFrame th {
            border-color: #2f3452;
        }
        .css-1offfwp {
            background-color: #1a1a2e;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def main() -> None:
    st.set_page_config(page_title="Amazon Beauty Tracker", layout="wide")
    render_dark_theme()

    st.title("Amazon Beauty Bestseller Dashboard")
    st.write("파싱된 `parsed.csv`를 자동으로 읽어 브랜드별 필터, 검색, 평점 등을 제공합니다.")

    rows = load_data(CSV_FILE)
    if not rows:
        return

    brands = ["All"] + sorted({row["Brand"] for row in rows if row["Brand"]})
    for i in range(0, len(brands), 6):
        row_brands = brands[i : i + 6]
        cols = st.columns(6)
        for col, brand in zip(cols, row_brands):
            if col.button(brand, key=f"brand_{brand}"):
                st.session_state["selected_brand"] = brand

    selected_brand = st.session_state.get("selected_brand", "All")
    query = st.text_input("제품명 검색", placeholder="제품명을 입력하세요...")

    filtered = apply_filters(rows, selected_brand, query)
    st.markdown(f"#### 필터: **{selected_brand}**  |  검색어: **{query or '전체'}**  |  결과: **{len(filtered)}개**")

    if filtered:
        display_rows = [
            {k: v for k, v in row.items() if k != "_full_title"}
            for row in filtered
        ]
        st.dataframe(display_rows, hide_index=True)
    else:
        st.warning("조건에 해당하는 제품이 없습니다.")


if __name__ == "__main__":
    main()
