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
        failed_pages = []
        for page_products, page_url in scrape_all_products():
            if not page_products:
                failed_pages.append(page_url)
                continue
            save_products(conn, page_products)
            total_saved += len(page_products)
            logger.info("Saved %d from current page.", len(page_products))
            
        if failed_pages or total_saved == 0:
            logger.error("Error, incomplete run. Saved %d. Failed pages: %s", total_saved, failed_pages)
            raise SystemExit(1)
            #raise ValueError("No product is Found. Layout may have changed.")
        logger.info("Finished. Saved %d total product records.", total_saved)
    finally:
        conn.close()


if __name__ == "__main__":
    main()

