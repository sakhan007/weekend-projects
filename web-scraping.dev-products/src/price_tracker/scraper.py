from urllib.parse import urljoin
import httpx2
import logging
from bs4 import BeautifulSoup
import time

START_URL = "https://web-scraping.dev/products"
logger = logging.getLogger(__name__)


def parse_page(html: bytes, page_url: str) -> tuple[list[dict], str | None]:
    soup = BeautifulSoup(html, "html.parser")
    cards = soup.find_all("div", class_="row product")
    #if not cards:
    #    #raise ValueError("No products found at {page_url}; layout may have changed.")
    #    logger.warning("No products found at %s; layout may have changed.", page_url)


    products = []
    for index, card in enumerate(cards, start=1):
        #if not card:
        #    logger.warning(f"Empat {page_url}")
        link_tag = card.select_one("div.description h3 a")
        img_tag = card.select_one("div.thumbnail img")
        desc_tag = card.select_one("div.short-description")
        price_tag = card.select_one("div.price")

        if not (link_tag and price_tag):
            logger.warning("Skipping card #%d on %s (missing link=%s, price=%s)",
                    index,
                    page_url,
                    link_tag is None,
                    price_tag is None,
                    )
            continue

        products.append(
            {
                "title": link_tag.get_text(strip=True),
                "url": urljoin(page_url,link_tag["href"]),
                "image_url": urljoin(page_url,img_tag["src"]) if img_tag else None,
                "description": desc_tag.get_text(strip=True) if desc_tag else None,
                "price": float(price_tag.get_text(strip=True)),
            }
        )
 
    if not cards:
        logger.warning("No product cards found at %s; layout may have changed.", page_url)
    elif not products:
        #raise ValueError("Found {len(cards)} products on {page_url} but none could be parsed.")
        logger.warning("Found %d product card at %s, but none could be parsed.", len(cards), page_url)


    # Extract "Next" (>) link once per page, outside the loop
    next_tag = soup.select_one("div.paging a:-soup-contains('>')")
    next_url = (
        urljoin(page_url, next_tag["href"])
        if next_tag and next_tag.get("href")
        else None
    )

    return products, next_url


def scrape_all_products(conn, start_url: str = START_URL, delay: float = 1.0) -> list[dict]:
    all_products: list[dict] = []
    visited: set[str] = set()
    next_url: str | None = start_url

    while next_url and next_url not in visited:
        visited.add(next_url)
        #print(f"Scraping: {next_url}")
        logger.info("Scraping: %s", next_url)

        response = httpx2.get(next_url, timeout=5.0)
        response.raise_for_status()

        page_products, next_url = parse_page(response.content, next_url)
        if next_url and next_url not in visited:
            time.sleep(delay)
        # Even empty pages or pages with no products are wellcomed. The following stopped it. It exited when the code found an empty page.
        # now, if a page is empty out of 5 pages.. all 4 pages with products will be scraped.
        #if not page_products:
        #    break
        save_products(conn, page_products)

        #all_products.extend(page_products)

    return all_products

