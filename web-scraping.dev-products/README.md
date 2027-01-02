# Price Tracker (`web-scraping.dev`)

A modular Python scraper that collects product metadata and tracks price history over time from [web-scraping.dev/products](https://web-scraping.dev/products), storing everything in a local SQLite database.

## Features

* **Dynamic pagination:** Traverses pages by following the next-page (`>`) link with a `visited` set to prevent infinite loops.
* **Resilient fetching:** Uses explicit timeouts (`5.0s`), polite delays (`1.0s`) between pages, and `fetch_with_retry()` with exponential backoff (`1s`, `2s`, `4s`) for network errors, `429` rate limits, and `5xx` responses (while failing immediately on non-retryable `4xx` errors).
* **Page-by-page persistence:** `scrape_all_products()` is a generator (`yield`) that hands each page off to `main.py` to save immediately, so a failure on a later page does not lose earlier pages.
* **Loud failure reporting:** Logs structured warnings for skipped cards or empty pages, tracks `failed_pages`, and exits with status code `1` (`SystemExit(1)`) if any page failed or zero products were saved.
* **Normalized URLs & integer-cent pricing:** Uses `urljoin()` for product, image, and pagination URLs, and parses prices with `Decimal` to store money as integer cents (`INTEGER`) instead of floating-point `REAL`.
* **Relational SQLite storage:**
  * `products` table uses `product_url` as a `PRIMARY KEY` with `ON CONFLICT ... DO UPDATE` (upsert), so re-running the scraper updates metadata without duplicating products.
  * `price_history` table appends timestamped prices linked via a `FOREIGN KEY` to `products` (`PRAGMA foreign_keys = ON`).
  * Indexed on `(product_url, scraped_at DESC)` for fast lookups of the latest price.
* **Modular `src/` layout:** Separates HTTP/parsing logic, database operations, and orchestration into clean modules installable as a CLI command.

## Project Structure

```text
.
├── pyproject.toml
├── README.md
└── src
    └── price_tracker
        ├── __init__.py
        ├── db.py        # SQLite connection, schema, upsert & price history inserts
        ├── scraper.py   # httpx2 fetching with retries, BeautifulSoup parsing, and pagination
        └── main.py      # Entry point tying the scraper and database together
```

## Setup & Usage

Requires Python 3.10+ and [`uv`](https://github.com/astral-sh/uv).

```bash
uv venv
source .venv/bin/activate
uv pip install -e .
price-tracker
```

Running `price-tracker` creates a `products.sqlite` file in the current working directory.

## Inspecting the Database

```bash
sqlite3 products.sqlite
```

```sql
.tables
SELECT COUNT(*) FROM products;
SELECT COUNT(*) FROM price_history;
SELECT product_title, product_url, last_seen_at FROM products LIMIT 5;
SELECT product_url, price / 100.0 AS price_usd, scraped_at FROM price_history LIMIT 5;
```

## Design Decisions

* **`product_url` as primary key:** Naturally deduplicates products across repeated scrapes.
* **`ON CONFLICT DO UPDATE` instead of `INSERT OR REPLACE`:** `INSERT OR REPLACE` deletes and re-inserts the row, which would trigger `ON DELETE CASCADE` and wipe out a product's price history.
* **Two-table schema:** Keeping `price` in `price_history` rather than `products` prevents new scrapes from overwriting historical prices.
* **Integer cents (`INTEGER`) for prices:** Avoids floating-point rounding bugs when storing or comparing currency values.
* **Generator-based scraping (`yield`):** Keeps `scraper.py` decoupled from SQLite while still committing each page to disk immediately after it is scraped.
* **Continue with `failed_pages` summary:** Scrapes remaining pages when one page returns no products, then logs the failed URLs and exits with code `1` so partial runs are never mistaken for complete successes.

## Roadmap

* \[x\] Add request timeouts, polite delays between pages, and retry/backoff handling for rate limits.
* \[x\] Add structured logging instead of `print` statements.
* \[x\] Save scraped products page-by-page using a generator.
* \[x\] Store prices as integer cents using `Decimal`.
* \[x\] Normalize product, image, and pagination URLs with `urljoin`.
* \[ \] Avoid inserting duplicate `price_history` rows when a product's price hasn't changed since the last scrape.
* \[ \] Add unit tests using saved HTML fixtures (`pytest`).
* \[ \] Build a Playwright version for client-rendered pages, benchmark it against `httpx2`, and add the timing comparison here.