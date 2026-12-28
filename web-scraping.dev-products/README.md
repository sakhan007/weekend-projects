# Price Tracker (`web-scraping.dev`)

A modular Python scraper that collects product metadata and tracks price history over time from [web-scraping.dev/products](https://web-scraping.dev/products), storing everything in a local SQLite database.

## Features

- **No hardcoded page count:** Traverses pagination dynamically by following the next-page (`>`) link with a `visited` set to prevent infinite loops.
- **Relational SQLite storage:**
  - `products` table uses `product_url` as a `PRIMARY KEY` with `ON CONFLICT ... DO UPDATE` (upsert), so re-running the scraper updates metadata without duplicating products.
  - `price_history` table appends timestamped prices linked via a `FOREIGN KEY` to `products` (`PRAGMA foreign_keys = ON`).
  - Indexed on `(product_url, scraped_at DESC)` for fast lookups of the latest price.
- **Modular `src/` layout:** Separates HTTP/parsing logic, database operations, and orchestration into clean modules installable as a CLI command.

## Project Structure

```text
.
├── pyproject.toml
├── README.md
└── src
    └── price_tracker
        ├── __init__.py
        ├── db.py        # SQLite connection, schema, upsert & price history inserts
        ├── scraper.py   # httpx2 requests, BeautifulSoup parsing, and pagination
        └── main.py      # Entry point tying the scraper and database together
```

## Setup & Usage

```bash
uv venv
source .venv/bin/activate
uv pip install -e .
price-tracker
```
Running price-tracker creates a products.sqlite file in the current working directory.

### Inspecting the Database

```bash
sqlite3 products.sqlite
.tables
SELECT COUNT(*) FROM products;
SELECT COUNT(*) FROM price_history;
SELECT product_title, product_url, last_seen_at FROM products LIMIT 5;

```

## Design Decisions

- product_url as primary key: Naturally deduplicates products across repeated scrapes.
- ON CONFLICT DO UPDATE instead of INSERT OR REPLACE: INSERT OR REPLACE deletes and re-inserts the row, which would trigger ON DELETE CASCADE and wipe out a product's price history.
- Two-table schema: Keeping price in price_history rather than products prevents new scrapes from overwriting historical prices.

## Roadmap
- [ ] Add request timeouts, polite delays between pages, and retry/backoff handling for rate limits.
- [ ] Add structured logging instead of print statements.
- [ ] Avoid inserting duplicate price_history rows when a product's price hasn't changed since the last scrape.
- [ ] Add unit tests using saved HTML fixtures (pytest).
- [ ] Build a Playwright version for client-rendered pages, benchmark it against httpx2, and add the timing comparison here.
