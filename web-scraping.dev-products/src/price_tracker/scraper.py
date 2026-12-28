from urllib.parse import urljoin
import httpx2
from bs4 import BeautifulSoup

START_URL = "https://web-scraping.dev/products"


def parse_page(html: bytes, page_url: str) -> tuple[list[dict], str | None]:
    soup = BeautifulSoup(html, "html.parser")
    cards = soup.find_all("div", class_="row product")

    products = []
    for card in cards:
        link_tag = card.select_one("div.description h3 a")
        img_tag = card.select_one("div.thumbnail img")
        desc_tag = card.select_one("div.short-description")
        price_tag = card.select_one("div.price")

        if not (link_tag and price_tag):
            continue

        products.append(
            {
                "title": link_tag.get_text(strip=True),
                "url": link_tag["href"],
                "image_url": img_tag["src"] if img_tag else None,
                "description": desc_tag.get_text(strip=True) if desc_tag else None,
                "price": float(price_tag.get_text(strip=True)),
            }
        )

    # Extract "Next" (>) link once per page, outside the loop
    next_tag = soup.select_one("div.paging a:-soup-contains('>')")
    next_url = (
        urljoin(page_url, next_tag["href"])
        if next_tag and next_tag.get("href")
        else None
    )

    return products, next_url


def scrape_all_products(start_url: str = START_URL) -> list[dict]:
    all_products: list[dict] = []
    visited: set[str] = set()
    next_url: str | None = start_url

    while next_url and next_url not in visited:
        visited.add(next_url)
        print(f"Scraping: {next_url}")

        response = httpx2.get(next_url)
        response.raise_for_status()

        page_products, next_url = parse_page(response.content, next_url)
        if not page_products:
            break

        all_products.extend(page_products)

    return all_products

