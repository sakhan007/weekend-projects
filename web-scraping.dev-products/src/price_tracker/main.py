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
        #single_page = scrape_all_products()
        total_saved = 0
        for page_products in scrape_all_products():
            if page_products:
                save_products(conn, page_products)
                total_saved += len(page_products)
                logger.info("Saved %d from current page.", len(page_products))
        if total_saved == 0:
            raise ValueError("No product is Found. Layout may have changed.")
        logger.info("Finished. Saved %d total product records to products.sqlite.", total_saved)
    finally:
        conn.close()


if __name__ == "__main__":
    main()

