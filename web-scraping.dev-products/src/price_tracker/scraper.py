from urllib.parse import urljoin
import httpx2
import logging
from bs4 import BeautifulSoup
import time
from decimal import Decimal

START_URL = "https://web-scraping.dev/products"
logger = logging.getLogger(__name__)

# to make sure the http request to page does not get failed at first try.
def fetch_with_retry(url:str, timeout: float = 5.0, max_retries: int = 3) -> httpx2.Response:
    for attempt in range(1,max_retries + 1):
        try:
            response = httpx2.get(url, timeout=timeout)
            if response.status_code == 429 or response.status_code >= 500:
                raise httpx2.HTTPStatusError(f"Retryable status {response.status_code}",
                                              request=response.request,
                                                response=response,
                )
            response.raise_for_status()
            return response
        except (httpx2.RequestError, httpx2.HTTPStatusError) as ex:
            # Don't retry client errors like 404.
            if isinstance(ex, httpx2.HTTPStatusError) and ex.response.status_code < 500 and ex.response.status_code !=429:
                raise
            if attempt == max_retries:
                raise
            wait = 2 ** (attempt - 1)
            logger.warning("Attempt %d/%d failed for %s (%s). Retrying in %ds...", attempt, max_retries, url, ex, wait)
            time.sleep(wait)                                                                       

# converting price in $(decimal) in to cents(integer)
def to_cents(price_str:str) -> int:
    d = Decimal(price_str.replace("$", "").replace(",", "").strip())
    return int(d * 100)                                                                                    
                                                                                    
def parse_page(html: bytes, page_url: str) -> tuple[list[dict], str | None]:
    soup = BeautifulSoup(html, "html.parser")
    cards = soup.find_all("div", class_="row product")
    #if not cards:
    #    #raise ValueError("No products found at {page_url}; layout may have changed.")
    #    logger.warning("No products found at %s; layout may have changed.", page_url)


    products = []
    for index, card in enumerate(cards, start=1):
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
                "image_url": urljoin(page_url,img_tag["src"]) if img_tag and img_tag.get('src') else None,
                "description": desc_tag.get_text(strip=True) if desc_tag else None,
                #"price": float(price_tag.get_text(strip=True)),
                "price" : to_cents(price_tag.get_text(strip=True)),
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


def scrape_all_products(start_url: str = START_URL, delay: float = 1.0): # -> list[dict]:
    #all_products: list[dict] = []
    visited: set[str] = set()
    next_url: str | None = start_url

    while next_url and next_url not in visited:
        visited.add(next_url)
        #print(f"Scraping: {next_url}")
        logger.info("Scraping: %s", next_url)

        #response = httpx2.get(next_url, timeout=5.0)
        #response.raise_for_status()
        response = fetch_with_retry(next_url, timeout=5.0)

        page_url = next_url
        page_products, next_url = parse_page(response.content, next_url) 
        # each single page scrap will have to saved first.
        yield page_products, page_url

        if next_url and next_url not in visited:
            time.sleep(delay)
        # Even empty pages or pages with no products are wellcomed. The following stopped it. It exited when the code found an empty page.
        # now, if a page is empty out of 5 pages.. all 4 pages with products will be scraped.
        #if not page_products:
        #    break

        # Do not touch database from inside the scraper.py.Why?
        # it will be a problem when writing tests.
        #save_products(conn, page_products)

        # this along with the return statement was part of non generator code.
        # here we are assembling all the scrape of pages and putting those scrap inside a list
        # and that list will be forwarded to main; which will put it in to database.
        #all_products.extend(page_products)

    # return all_products

