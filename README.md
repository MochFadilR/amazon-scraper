# Amazon AU Scraper

A collection of Python-based web scrapers for large-scale product data collection on Amazon Australia. Built with `undetected-chromedriver` to handle browser automation and anti-bot measures.

## Scripts

### 1. `bestseller_scraper.py` — Best Seller ASIN Scraper

Traverses Amazon AU's best seller hierarchy (category → subcategory → sub-subcategory) and extracts ASINs from every page, including infinite scroll.

**Key features:**
- Auto-traverses category hierarchy via XPath
- Handles infinite scroll to load all products
- Pagination support across multiple pages
- Multithreaded via `ThreadPoolExecutor`

**Output:** One CSV per category containing a list of ASINs.

---

### 2. `item_url_scraper.py` — Product URL & ASIN Scraper

Scrapes product URLs and ASINs across 60+ manually curated categories on Amazon AU, with deduplication and clean CSV output.

**Key features:**
- Covers 60+ categories (fashion, electronics, beauty, automotive, home, sports, and more)
- Iterative pagination (no recursion) — stable for large category runs
- ASIN deduplication within each run
- Auto-generates CSV header on first write
- Round-robin chunk splitting for even load distribution across threads
- Graceful driver cleanup via `finally` block

**Output:** One CSV per category containing product URL, ASIN, and category name.

---

## Tech Stack

- Python 3
- Selenium + undetected-chromedriver
- Parsel (XPath parsing)
- ThreadPoolExecutor (concurrency)

## Output Structure

```
amazon_output_20250605/
├── best_seller_Beauty_20250605.csv       ← from bestseller_scraper.py
├── best_seller_Electronics_20250605.csv
├── amazon_item_urls_phone.csv            ← from item_url_scraper.py
├── amazon_item_urls_skin care.csv
└── ...
```

`bestseller_scraper.py` outputs ASINs only. `item_url_scraper.py` outputs:

| url | asin | category |
|-----|------|----------|
| https://www.amazon.com.au/... | B09XYZ123 | phone |

## Setup

1. Install dependencies:
   ```bash
   pip install selenium undetected-chromedriver parsel
   ```

2. For `bestseller_scraper.py`, add your Amazon AU session cookie in `driver_setup()`:
   ```python
   'Cookie': 'YOUR_AMAZON_SESSION_COOKIE_HERE'
   ```

3. For `item_url_scraper.py`, ensure ChromeDriver is available at `/usr/local/bin/chromedriver`, or update the path in `driver_setup()`.

4. Run either script:
   ```bash
   python bestseller_scraper.py
   python item_url_scraper.py
   ```

## Configuration

**`bestseller_scraper.py`**

| Variable | Description |
|----------|-------------|
| `num_of_threads` | Number of parallel browser instances |
| `url_list` | List of `[category_name, url]` pairs to scrape |

**`item_url_scraper.py`**

| Variable | Description |
|----------|-------------|
| `NUM_THREADS` | Number of parallel browser instances (default: 2) |
| `url_list` | List of `[url, category_name]` pairs to scrape |

## Notes

- `item_url_scraper.py` runs in headless mode by default (`--headless=new`)
- `bestseller_scraper.py` requires a valid Amazon AU session cookie for authenticated access
- Duplicate URLs in `url_list` are automatically removed before processing in `item_url_scraper.py`
