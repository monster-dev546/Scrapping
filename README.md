# Product Scraper (Playwright + Domain Adapters)

Python scraper that reads product URLs, loads pages in real Chromium, extracts normalized product data, and exports JSON + CSV.

## Extracted Fields

- `product_name`
- `brand`
- `size_volume`
- `price`
- `description`
- `ingredients`
- `image_url`

Each record also includes:

- `url`
- `source_domain`
- `adapter`
- `confidence`
- `missing_fields`
- `extracted_at`

## Project Structure

- `run_scraper.py`: CLI entry point.
- `scraper/browser.py`: browser lifecycle + human-style browsing flow.
- `scraper/adapters/`: domain adapters (`walmart`, `target`, `foodcity`, `generic` fallback).
- `scraper/runner.py`: orchestration, retries, blocked-page detection, reporting.
- `scraper/exporters.py`: JSON/CSV/report writers.
- `scraper/utils.py`: parsing, normalization, and quality helpers.

## Setup

```bash
# Ubuntu/Debian (if venv/pip is missing)
sudo apt update
sudo apt install -y python3-venv python3-pip

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m playwright install --with-deps chromium
```

## Run

Headless:

```bash
python3 run_scraper.py \
  --input URLs.txt \
  --json-out outputs/products.json \
  --csv-out outputs/products.csv \
  --report-out outputs/run_report.json \
  --headless true \
  --retries 1
```

Headed (recommended when anti-bot pages appear):

```bash
python3 run_scraper.py \
  --input URLs.txt \
  --json-out outputs/products.json \
  --csv-out outputs/products.csv \
  --report-out outputs/run_report.json \
  --headless false \
  --retries 1
```

Persistent session reuse + manual warm-up (recommended for Walmart):

```bash
python3 run_scraper.py \
  --input URLs.txt \
  --json-out outputs/products.json \
  --csv-out outputs/products.csv \
  --report-out outputs/run_report.json \
  --headless false \
  --profile-dir .session/profile-main \
  --warmup-url https://www.walmart.com/ \
  --warmup-prompt true \
  --inter-url-delay-min-ms 3000 \
  --inter-url-delay-max-ms 7000 \
  --retries 1
```

## Outputs

- `outputs/products.json`
- `outputs/products.csv`
- `outputs/run_report.json`
- `outputs/errors/*.png` and `outputs/errors/*.html` for failed attempts

## Reliability Features

- Per-URL retries with exponential backoff.
- Site-specific selectors plus JSON-LD/meta fallbacks.
- Field normalization and confidence scoring.
- Automatic blocked/interstitial page detection (e.g., bot challenge pages) so false-success extraction is avoided.
- Error artifacts (screenshot + HTML) for debugging.
- Optional persistent browser profile/session reuse across runs.
- Optional warm-up URL step before batch scraping.
- Configurable pacing delay between URLs.

## Notes

- Some URLs may be unavailable or DNS-unreachable at runtime.
- Anti-bot behavior is environment-dependent and can vary between runs.
