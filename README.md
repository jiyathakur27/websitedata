# Website to Excel Extractor

A small Flask web app that accepts a website URL, fetches publicly available content, and returns an Excel workbook containing:

- Page metadata
- Parsed text snippets (`h1`, `h2`, `h3`, `p`, `li`)
- Hyperlinks
- Any HTML tables found on the page

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Open `http://localhost:8000`.

## Usage

1. Paste a full URL (must start with `http://` or `https://`).
2. Click **Extract & Download Excel**.
3. Download `website_data.xlsx`.

## Notes

- This app only works with websites accessible from the server where it runs.
- Always respect website terms of service and applicable laws for scraping/extraction.
