from __future__ import annotations

import argparse
from pathlib import Path
from urllib.parse import urlparse

import pandas as pd
import requests
from bs4 import BeautifulSoup

REQUEST_TIMEOUT_SECONDS = 15
MAX_TEXT_ROWS = 200
MAX_LINK_ROWS = 500


def is_valid_http_url(url: str) -> bool:
    try:
        parsed = urlparse(url)
        return parsed.scheme in {"http", "https"} and bool(parsed.netloc)
    except ValueError:
        return False


def extract_page_data(url: str) -> dict:
    response = requests.get(url, timeout=REQUEST_TIMEOUT_SECONDS)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    page_title = soup.title.get_text(strip=True) if soup.title else ""

    try:
        tables = pd.read_html(response.text)
    except ValueError:
        tables = []

    text_elements = []
    for tag in soup.find_all(["h1", "h2", "h3", "p", "li"]):
        text = tag.get_text(" ", strip=True)
        if text:
            text_elements.append({"tag": tag.name, "text": text})

    links = []
    for anchor in soup.find_all("a", href=True):
        links.append(
            {
                "text": anchor.get_text(" ", strip=True),
                "href": anchor.get("href", ""),
            }
        )

    return {
        "source_url": url,
        "title": page_title,
        "status_code": response.status_code,
        "tables": tables,
        "text_elements": text_elements,
        "links": links,
    }


def build_excel_file(data: dict, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
        metadata_df = pd.DataFrame(
            [
                {
                    "Source URL": data["source_url"],
                    "Page Title": data["title"],
                    "HTTP Status": data["status_code"],
                    "Tables Found": len(data["tables"]),
                    "Text Rows": len(data["text_elements"]),
                    "Links Found": len(data["links"]),
                }
            ]
        )
        metadata_df.to_excel(writer, sheet_name="Metadata", index=False)

        text_df = pd.DataFrame(data["text_elements"][:MAX_TEXT_ROWS])
        if not text_df.empty:
            text_df.to_excel(writer, sheet_name="Text Content", index=False)

        links_df = pd.DataFrame(data["links"][:MAX_LINK_ROWS])
        if not links_df.empty:
            links_df.to_excel(writer, sheet_name="Links", index=False)

        for idx, table in enumerate(data["tables"], start=1):
            table.to_excel(writer, sheet_name=f"Table {idx}"[:31], index=False)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Extract public webpage content and save it to an Excel file."
    )
    parser.add_argument("url", help="Target website URL (must start with http:// or https://)")
    parser.add_argument(
        "-o",
        "--output",
        default="website_data.xlsx",
        help="Output Excel path (default: website_data.xlsx)",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    url = args.url.strip()
    output_path = Path(args.output)

    if not is_valid_http_url(url):
        print("Error: URL must start with http:// or https:// and include a valid host.")
        return 1

    try:
        page_data = extract_page_data(url)
        build_excel_file(page_data, output_path)
    except requests.RequestException as exc:
        print(f"Error fetching website: {exc}")
        return 2
    except Exception as exc:  # noqa: BLE001
        print(f"Unexpected error: {exc}")
        return 3

    print(f"Done. Excel saved to: {output_path.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
