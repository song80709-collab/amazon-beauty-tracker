import argparse
import csv
from pathlib import Path


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="ko">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Amazon Bestseller Table</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 24px; }}
        table {{ border-collapse: collapse; width: 100%; }}
        th, td {{ border: 1px solid #ccc; padding: 10px; text-align: left; }}
        th {{ background: #f5f5f5; }}
        tr:nth-child(even) {{ background: #fafafa; }}
        caption {{ font-size: 1.2em; margin-bottom: 12px; }}
    </style>
</head>
<body>
    <table>
        <caption>Amazon Beauty Bestseller</caption>
        <thead>
            <tr>{header_cells}</tr>
        </thead>
        <tbody>
            {rows}
        </tbody>
    </table>
</body>
</html>
"""


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Convert a CSV file into a simple HTML table."
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=Path("parsed.csv"),
        help="Input CSV file path. Default is parsed.csv.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("parsed.html"),
        help="Output HTML file path. Default is parsed.html.",
    )
    return parser


def escape_html(text: str) -> str:
    return (
        text.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace('"', "&quot;")
            .replace("'", "&#39;")
    )


def render_table(rows: list[dict[str, str]], fieldnames: list[str]) -> str:
    header_cells = "".join(f"<th>{escape_html(name)}</th>" for name in fieldnames)
    row_html = []
    for row in rows:
        cells = "".join(f"<td>{escape_html(row.get(name, ""))}</td>" for name in fieldnames)
        row_html.append(f"<tr>{cells}</tr>")
    return HTML_TEMPLATE.format(header_cells=header_cells, rows="\n            ".join(row_html))


def read_csv(input_path: Path) -> tuple[list[dict[str, str]], list[str]]:
    if not input_path.exists():
        raise FileNotFoundError(f"Input CSV not found: {input_path}")

    with input_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        rows = [row for row in reader]
        return rows, reader.fieldnames or []


def write_html(content: str, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as f:
        f.write(content)


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    rows, fieldnames = read_csv(args.input)
    if not rows:
        print("입력 CSV 파일에 데이터가 없습니다.")
        return

    html = render_table(rows, fieldnames)
    write_html(html, args.output)
    print(f"HTML 파일로 저장됨: {args.output}")


if __name__ == "__main__":
    main()
