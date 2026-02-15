# Website to Excel Extractor (Local Project)

This is a **local Python project** (not a website).

It takes a website URL and exports useful page data into an Excel file:

- Metadata (source URL, title, status code)
- Text snippets (`h1`, `h2`, `h3`, `p`, `li`)
- Links (`a[href]`)
- HTML tables (if present)

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Usage

```bash
python app.py "https://example.com"
```

Optional output path:

```bash
python app.py "https://example.com" --output outputs/example.xlsx
```

By default, output file is `website_data.xlsx`.

## Notes

- Works only for publicly accessible pages.
- Respect each site's terms of service and applicable laws.
- Very dynamic pages (client-rendered) may not expose all data in raw HTML.
