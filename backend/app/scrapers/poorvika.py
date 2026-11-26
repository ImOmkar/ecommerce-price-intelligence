
import json
import logging
import re
import time
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from app.scrapers.base_scraper import BaseScraper
from app.scrapers.schemas import ScrapedProduct
from app.services.product_normalizer import ProductNormalizer


logger = logging.getLogger(__name__)


class PoorvikaScraper(BaseScraper):

    CATEGORY_URL = "https://www.poorvika.com/smartphones/s"
    REQUEST_TIMEOUT = 20
    REQUEST_DELAY = 1
    MAX_PRODUCTS_PER_SEARCH = 10

    def __init__(self, retailer):
        super().__init__(retailer)

        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/130.0.0.0 Safari/537.36"
            ),
            "Accept": (
                "text/html,application/xhtml+xml,"
                "application/xml;q=0.9,*/*;q=0.8"
            ),
        })
        
        
    @staticmethod
    def _extract_catalogue_name(anchor):
        raw_name = anchor.get_text(" ", strip=True)

        if not raw_name:
            return None

        # Keep the first complete product title, including its
        # variant details, and discard duplicated promotional text.
        match = re.match(
            r"^(.*?\([^)]*\))",
            raw_name
        )

        if match:
            return match.group(1).strip()

        return raw_name

    @staticmethod
    def _normalize_url(url):
        parsed = urlparse(url)

        return (
            f"{parsed.scheme}://{parsed.netloc}"
            f"{parsed.path.rstrip('/')}"
        )

    @staticmethod
    def _extract_product_json(soup):
        """
        Extract the Product JSON-LD object from the page.
        Supports both individual Product objects and @graph.
        """

        def find_product(data):
            if isinstance(data, list):
                for item in data:
                    result = find_product(item)
                    if result:
                        return result

            elif isinstance(data, dict):
                schema_type = data.get("@type", [])

                if isinstance(schema_type, str):
                    schema_type = [schema_type]

                if "Product" in schema_type:
                    return data

                for value in data.values():
                    result = find_product(value)
                    if result:
                        return result

            return None

        for script in soup.find_all(
            "script",
            type="application/ld+json"
        ):
            try:
                data = json.loads(script.string or script.get_text())
            except (json.JSONDecodeError, TypeError):
                continue

            product = find_product(data)

            if product:
                return product

        return None

    @staticmethod
    def _extract_offer(product_data):
        offers = product_data.get("offers")

        if isinstance(offers, list):
            offers = offers[0] if offers else None

        if not isinstance(offers, dict):
            return {}

        return offers

    @staticmethod
    def _extract_brand(product_data):
        brand = product_data.get("brand")

        if isinstance(brand, dict):
            return brand.get("name")

        if isinstance(brand, str):
            return brand

        return None

    
    @staticmethod
    def _extract_image(product_data, page_html=None):
        images = product_data.get("image")

        if isinstance(images, str):
            images = [images]

        if isinstance(images, list):
            for image in images:
                if not isinstance(image, str):
                    continue

                if "noimageavailable" not in image.lower():
                    return image

        # Poorvika stores actual product images in embedded page data.
        if page_html:
            image_urls = re.findall(
                r'https?://img-prd-pim\.poorvika\.com/product/[^"\'\s<>]+?\.(?:webp|jpg|jpeg|png)',
                page_html,
                re.I,
            )

            if image_urls:
                return image_urls[0]

        return None


    @staticmethod
    def _extract_colour(product_name):
        """
        Poorvika titles commonly contain:
        Vivo T5x 5G (Flame Red, 6GB-128GB)
        """

        match = re.search(r"\(([^)]*)\)", product_name)

        if not match:
            return None

        parts = [
            part.strip()
            for part in match.group(1).split(",")
        ]

        for part in parts:
            if not part:
                continue

            if re.search(r"\b\d+\s*(?:gb|tb)\b", part, re.I):
                continue

            if re.search(r"\bram\b", part, re.I):
                continue

            return part

        return None

    @staticmethod
    def _extract_availability(soup, schema_availability=None):
        """
        Prefer visible product-page availability over JSON-LD,
        because structured availability may be stale.
        """

        product_container = soup.select_one(
            '[class*="product_detail"], '
            '[class*="product_container"]'
        )

        page_text = (
            product_container.get_text(" ", strip=True)
            if product_container
            else soup.get_text(" ", strip=True)
        )

        normalized = page_text.lower()

        if "currently out of stock" in normalized:
            return "out_of_stock"

        if re.search(r"\bout of stock\b", normalized):
            return "out_of_stock"

        if re.search(r"\bin stock\b", normalized):
            return "in_stock"

        if schema_availability:
            value = str(schema_availability).lower()

            if "instock" in value:
                return "in_stock"

            if "outofstock" in value:
                return "out_of_stock"

            if "preorder" in value:
                return "preorder"

        return "unknown"

    def _get_catalogue_products(self, model):
        response = self.session.get(
            self.CATEGORY_URL,
            timeout=self.REQUEST_TIMEOUT,
        )
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "lxml")

        requested_model = ProductNormalizer.normalize_model_key(
            model
        )

        if not requested_model:
            return []

        matched_products = []
        seen_urls = set()

        for anchor in soup.find_all("a", href=True):
            href = anchor.get("href", "").strip()

            if not href:
                continue

            product_url = urljoin(self.CATEGORY_URL, href)
            parsed = urlparse(product_url)

            if parsed.netloc.lower() not in {
                "www.poorvika.com",
                "poorvika.com",
            }:
                continue

            if not parsed.path.rstrip("/").endswith("/p"):
                continue

            normalized_url = self._normalize_url(product_url)

            if normalized_url in seen_urls:
                continue

            product_name = self._extract_catalogue_name(anchor)

            if not product_name:
                continue

            candidate_model = ProductNormalizer.normalize_model_key(
                product_name
            )

            if candidate_model != requested_model:
                continue

            seen_urls.add(normalized_url)

            matched_products.append({
                "product_name": product_name,
                "product_url": normalized_url,
            })

            if len(matched_products) >= self.MAX_PRODUCTS_PER_SEARCH:
                break

        return matched_products

    def _scrape_product(self, catalogue_product):
        response = self.session.get(
            catalogue_product["product_url"],
            timeout=self.REQUEST_TIMEOUT,
        )
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "lxml")

        product_data = self._extract_product_json(soup)

        if not product_data:
            logger.warning(
                "Poorvika product JSON-LD not found: %s",
                catalogue_product["product_url"],
            )
            return None

        offer = self._extract_offer(product_data)

        product_name = (
            product_data.get("name")
            or catalogue_product["product_name"]
        )

        brand = self._extract_brand(product_data)

        if not brand:
            logger.warning(
                "Poorvika product brand missing: %s",
                catalogue_product["product_url"],
            )
            return None

        price = offer.get("price")

        try:
            selling_price = float(price) if price is not None else None
        except (ValueError, TypeError):
            selling_price = None

        availability = self._extract_availability(
            soup,
            offer.get("availability"),
        )

        return ScrapedProduct(
            product_name=product_name,
            product_url=self._normalize_url(
                response.url
            ),
            source=self.retailer.name,
            retailer_product_id=(
                str(product_data.get("sku"))
                if product_data.get("sku") is not None
                else None
            ),
            brand=brand,
            storage_gb=ProductNormalizer.extract_storage(
                product_name
            ),
            colour=self._extract_colour(product_name),
            image_url=self._extract_image(product_data, response.text),
            seller="Poorvika",
            currency=offer.get("priceCurrency", "INR"),
            selling_price=selling_price,
            availability=availability,
        )

    def search(self, model, storage_gb=None, colour=None):
        catalogue_products = self._get_catalogue_products(model)

        results = []

        for index, catalogue_product in enumerate(catalogue_products):
            if index > 0:
                time.sleep(self.REQUEST_DELAY)

            try:
                product = self._scrape_product(catalogue_product)

                if product is None:
                    continue

                if (
                    storage_gb is not None
                    and product.storage_gb != storage_gb
                ):
                    continue

                if (
                    colour
                    and ProductNormalizer.normalize_colour(
                        product.colour
                    ) != ProductNormalizer.normalize_colour(colour)
                ):
                    continue

                results.append(product)

            except requests.RequestException:
                logger.exception(
                    "Poorvika request failed for product: %s",
                    catalogue_product["product_url"],
                )

            except (ValueError, TypeError, KeyError):
                logger.exception(
                    "Could not parse Poorvika product: %s",
                    catalogue_product["product_url"],
                )

        return results
