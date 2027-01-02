import sqlite3
from pathlib import Path

CREATE_PRODUCTS_TABLE = """
CREATE TABLE IF NOT EXISTS products (
    product_url TEXT PRIMARY KEY,
    product_title TEXT NOT NULL,
    product_thumbnail_url TEXT,
    product_description TEXT,
    last_seen_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""

CREATE_PRICE_HISTORY_TABLE = """
CREATE TABLE IF NOT EXISTS price_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_url TEXT NOT NULL,
    price INTEGER NOT NULL,
    scraped_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (product_url) REFERENCES products(product_url) ON DELETE CASCADE
);
"""

CREATE_PRICE_HISTORY_INDEX = """
CREATE INDEX IF NOT EXISTS idx_price_history_product_time
    ON price_history (product_url, scraped_at DESC);
"""


def get_connection(db_path: str | Path = "products.sqlite") -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    with conn:
        conn.execute(CREATE_PRODUCTS_TABLE)
        conn.execute(CREATE_PRICE_HISTORY_TABLE)
        conn.execute(CREATE_PRICE_HISTORY_INDEX)


def save_products(conn: sqlite3.Connection, products: list[dict]) -> None:
    with conn:
        for item in products:
            conn.execute(
                """
                INSERT INTO products (
                    product_url, product_title, product_thumbnail_url, product_description, last_seen_at
                )
                VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(product_url) DO UPDATE SET
                    product_title = excluded.product_title,
                    product_thumbnail_url = excluded.product_thumbnail_url,
                    product_description = excluded.product_description,
                    last_seen_at = CURRENT_TIMESTAMP
                """,
                (item["url"], item["title"], item["image_url"], item["description"]),
            )
            conn.execute(
                """
                INSERT INTO price_history (product_url, price)
                VALUES (?, ?)
                """,
                (item["url"], item["price"]),
            )

