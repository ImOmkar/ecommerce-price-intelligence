
import logging
import re
import json
import time

from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
import requests
from bs4 import BeautifulSoup

from app.scrapers.base_scraper import BaseScraper
from app.scrapers.schemas import ScrapedProduct
from app.services.product_normalizer import ProductNormalizer
import logging

logger = logging.getLogger(__name__)


class VijaySalesScraper(BaseScraper):
    BASE_URL = "https://www.vijaysales.com"
    REQUEST_TIMEOUT = 20
    
    CATEGORY_URL = "https://www.vijaysales.com/c/smartphones/"
    MAX_PRODUCTS_PER_SEARCH = 10
    REQUEST_DELAY = 1

    HEADERS = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/130.0.0.0 Safari/537.36"
        )
    }

    def __init__(self, retailer):
        super().__init__(retailer)
        self.session = requests.Session()
        self.session.headers.update(self.HEADERS)
    
    def _extract_category_products(self, soup):
        products = []
        scripts = soup.find_all("script", type="application/ld+json")

        def process_jsonld(data):
            if isinstance(data, list):
                for item in data:
                    process_jsonld(item)

            elif isinstance(data, dict):
                schema_type = data.get("@type")

                if schema_type == "ItemList" or (
                    isinstance(schema_type, list)
                    and "ItemList" in schema_type
                ):
                    for entry in data.get("itemListElement", []):
                        if not isinstance(entry, dict):
                            continue

                        # Vijay Sales provides URL and name directly
                        # on ListItem in some ItemList structures.
                        url = entry.get("url")
                        name = entry.get("name", "")

                        # Other structures may nest product data
                        # inside the "item" property.
                        item = entry.get("item")

                        if isinstance(item, dict):
                            url = url or item.get("url")
                            name = name or item.get("name", "")
                        elif isinstance(item, str):
                            url = url or item

                        if url:
                            products.append({
                                "name": name,
                                "url": urljoin(self.CATEGORY_URL, url)
                            })

                # Handle nested JSON-LD structures.
                for value in data.values():
                    if isinstance(value, (dict, list)):
                        process_jsonld(value)

        for script in scripts:
            try:
                data = json.loads(script.string or script.get_text())
                process_jsonld(data)
            except (json.JSONDecodeError, TypeError):
                logger.warning("Unable to parse Vijay Sales JSON-LD")

        unique_products = {}

        for product in products:
            product_key = self._get_product_key(product["url"])

            if product_key not in unique_products:
                unique_products[product_key] = product.copy()

            elif not unique_products[product_key]["name"] and product["name"]:
                unique_products[product_key]["name"] = product["name"]

        return list(unique_products.values())


    def search(self, model, storage_gb=None, colour=None):
        response = self.session.get(
            self.CATEGORY_URL,
            timeout=20
        )
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "lxml")
        category_products = self._extract_category_products(soup)

        model_tokens = re.findall(r"[a-z0-9]+", model.lower())

        matching_products = []

        for product in category_products:
            url_slug = urlparse(product["url"]).path.rstrip("/").split("/")[-1]
            searchable_text = (
                f"{product['name']} {url_slug}"
            ).lower().replace("-", " ")

            if all(token in searchable_text for token in model_tokens):
                matching_products.append(product)

        results = []

        for index, product in enumerate(
            matching_products[:self.MAX_PRODUCTS_PER_SEARCH]
        ):
            try:
                parsed_product = self.parse_product_page(product["url"])

                if not parsed_product:
                    continue

                if storage_gb is not None:
                    if parsed_product.storage_gb != storage_gb:
                        continue

                if colour:
                    product_colour = (parsed_product.colour or "").lower()

                    if colour.lower() not in product_colour:
                        continue

                results.append(parsed_product)

            except Exception:
                logger.exception(
                    "Failed to parse Vijay Sales product: %s",
                    product["url"]
                )

            if index < len(matching_products[:self.MAX_PRODUCTS_PER_SEARCH]) - 1:
                time.sleep(self.REQUEST_DELAY)

        return results

    @staticmethod
    def _extract_retailer_product_id(product_url):
        path_parts = [
            part
            for part in urlparse(product_url).path.split("/")
            if part
        ]

        try:
            product_index = path_parts.index("p")
            return path_parts[product_index + 1]
        except (ValueError, IndexError):
            return None
    
    @staticmethod
    def _is_visible(element):
        if element is None:
            return False

        classes = element.get("class", [])

        return (
            "d-none" not in classes
            and "hidden" not in classes
            and element.get("aria-hidden") != "true"
        )


    @classmethod
    def _extract_availability(cls, soup):
        stock_element = soup.select_one(".instock__text")

        if cls._is_visible(stock_element):
            return "in_stock"

        unavailable_element = soup.select_one(
            ".product__price--buynow.disabled"
        )

        if cls._is_visible(unavailable_element):
            text = unavailable_element.get_text(" ", strip=True).lower()

            if "currently unavailable" in text:
                return "out_of_stock"

        return "unknown"


    @classmethod
    def _extract_emi_availability(cls, soup):
        emi_element = soup.select_one(".product__price--emi-options")

        if not cls._is_visible(emi_element):
            return False

        return "emi" in emi_element.get_text(" ", strip=True).lower()

    
    @staticmethod
    def _get_product_key(product_url):
        path_segments = [
            segment
            for segment in urlparse(product_url).path.split("/")
            if segment
        ]

        numeric_ids = [
            segment
            for segment in path_segments
            if segment.isdigit()
        ]

        return numeric_ids[-1] if numeric_ids else product_url

    @staticmethod
    def _extract_price(element):
        if not element:
            return None

        value = element.get_text(" ", strip=True)
        digits = re.sub(r"[^\d.]", "", value)

        if not digits:
            return None

        try:
            return float(digits)
        except ValueError:
            return None

    def parse_product_page(self, product_url):
        response = self.session.get(
            product_url,
            timeout=self.REQUEST_TIMEOUT
        )
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "lxml")
        
        availability = self._extract_availability(soup)

        # Product name
        heading = soup.find("h1")
        product_name = (
            heading.get_text(" ", strip=True)
            if heading
            else soup.title.get_text(" ", strip=True)
            if soup.title
            else ""
        )
        
        colour = None

        colour_match = re.search(
            r"\|\s*([^|]+)\s*$",
            product_name
        )

        if colour_match:
            colour = colour_match.group(1).strip()

        # Primary price elements
        selling_element = soup.select_one(
            ".product__price--vsp"
        )

        mrp_element = soup.select_one(
            ".product__price--mrp"
        )

        selling_price = self._extract_price(selling_element)
        mrp = self._extract_price(mrp_element)

        # Discount calculation
        discount_amount = None
        discount_percentage = None

        if mrp is not None and selling_price is not None:
            discount_amount = round(mrp - selling_price, 2)

            if mrp > 0:
                discount_percentage = round(
                    (discount_amount / mrp) * 100,
                    2
                )

        # Product image
        image_element = soup.select_one(
            ".carousel__currentImage"
        )

        image_url = (
            urljoin(response.url, image_element.get("src"))
            if image_element and image_element.get("src")
            else None
        )

        # Extract storage from product name
        storage_gb = ProductNormalizer.extract_storage(
            product_name
        )

        # Extract basic brand from product name
        brand = product_name.split()[0] if product_name else None
        
        availability = self._extract_availability(soup)
        emi_available = self._extract_emi_availability(soup)

        return ScrapedProduct(
            product_name=product_name,
            product_url=response.url,
            source=self.retailer.name,
            brand=brand,
            model=product_name,
            colour=colour,
            storage_gb=storage_gb,
            image_url=image_url,
            currency="INR",
            mrp=mrp,
            selling_price=selling_price,
            availability=availability,
            emi_available=emi_available,
            retailer_product_id=self._extract_retailer_product_id(response.url),
            scraped_at=None
        )
