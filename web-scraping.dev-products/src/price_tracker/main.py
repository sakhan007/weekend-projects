from price_tracker.db import get_connection, init_db, save_products
from price_tracker.scraper import scrape_all_products


def main() -> None:
    conn = get_connection("products.sqlite")
    try:
        init_db(conn)
        products = scrape_all_products()
        save_products(conn, products)
        print(f"Saved {len(products)} product records to products.sqlite.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()

