from io import BytesIO
from urllib.parse import urlparse

import pandas as pd
import requests
from bs4 import BeautifulSoup
from flask import Flask, render_template, request, send_file

app = Flask(__name__)

REQUEST_TIMEOUT_SECONDS = 15
MAX_TEXT_ROWS = 200
MAX_LINK_ROWS = 500


def _is_valid_http_url(url: str) -> bool:
    try:
        parsed = urlparse(url)
        return parsed.scheme in {"http", "https"} and bool(parsed.netloc)
    except ValueError:
        return False


def _extract_page_data(url: str) -> dict:
    response = requests.get(url, timeout=REQUEST_TIMEOUT_SECONDS)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")

    page_title = soup.title.get_text(strip=True) if soup.title else ""

    tables = pd.read_html(response.text)

    text_elements = []
    for tag in soup.find_all(["h1", "h2", "h3", "p", "li"]):
        text = tag.get_text(" ", strip=True)
        if text:
            text_elements.append({"tag": tag.name, "text": text})

    links = []
    for anchor in soup.find_all("a", href=True):
        link_text = anchor.get_text(" ", strip=True)
        href = anchor.get("href", "")
        links.append({"text": link_text, "href": href})

    return {
        "source_url": url,
        "title": page_title,
        "status_code": response.status_code,
        "tables": tables,
        "text_elements": text_elements,
        "links": links,
    }


def _build_excel_file(data: dict) -> BytesIO:
    output = BytesIO()

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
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

        if data["tables"]:
            for idx, table in enumerate(data["tables"], start=1):
                sheet_name = f"Table {idx}"[:31]
                table.to_excel(writer, sheet_name=sheet_name, index=False)

    output.seek(0)
    return output


@app.get("/")
def index():
    return render_template("index.html")


@app.post("/extract")
def extract():
    target_url = request.form.get("url", "").strip()
    if not _is_valid_http_url(target_url):
        return render_template(
            "index.html",
            error="Please provide a valid website URL that starts with http:// or https://.",
            submitted_url=target_url,
        )

    try:
        page_data = _extract_page_data(target_url)
        excel_file = _build_excel_file(page_data)
    except requests.RequestException as exc:
        return render_template(
            "index.html",
            error=f"Could not fetch the website: {exc}",
            submitted_url=target_url,
        )
    except ValueError:
        return render_template(
            "index.html",
            error="No tabular data could be parsed. Try a different website.",
            submitted_url=target_url,
        )
    except Exception as exc:  # noqa: BLE001
        return render_template(
            "index.html",
            error=f"Unexpected error: {exc}",
            submitted_url=target_url,
        )

    download_name = "website_data.xlsx"
    return send_file(
        excel_file,
        as_attachment=True,
        download_name=download_name,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, debug=True)
