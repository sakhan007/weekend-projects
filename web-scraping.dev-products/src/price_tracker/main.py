from price_tracker.db import get_connection, init_db, save_products
from price_tracker.scraper import scrape_all_products
import logging


def main() -> None:
    logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
            )
    logger = logging.getLogger(__name__)
    conn = get_connection("products.sqlite")
    try:
        init_db(conn)
        scrape_all_products(conn)
        #if not products:
        #    raise ValueError("No products found, layout may have been changed")
        #save_products(conn, products)
        # print(f"Saved {len(products)} product records to products.sqlite.")
        logger.info("Saved %d product records to products.sqlite.", len(products))
    finally:
        conn.close()


if __name__ == "__main__":
    main()

