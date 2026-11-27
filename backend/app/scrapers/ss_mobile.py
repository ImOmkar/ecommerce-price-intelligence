import logging
import re
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from app.scrapers.base_scraper import BaseScraper
from app.scrapers.schemas import ScrapedProduct
from app.services.product_normalizer import ProductNormalizer


logger = logging.getLogger(__name__)


class SSMobileScraper(BaseScraper):

    CATEGORY_URL = "https://ssmobile.com/in/home/shop"
    REQUEST_TIMEOUT = 20
    MAX_PRODUCTS_PER_SEARCH = 20

    ALLOWED_HOSTS = {"ssmobile.com", "www.ssmobile.com"}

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
    def _extract_price(element):
        if element is None:
            return None

        text = element.get_text(" ", strip=True)
        match = re.search(r"[\d,]+(?:\.\d{1,2})?", text)

        if not match:
            return None

        try:
            return float(match.group(0).replace(",", ""))
        except (ValueError, TypeError):
            return None

    @staticmethod
    def _extract_brand(product_name):
        name = product_name.strip()

        if re.match(r"^iphone\b", name, re.I):
            return "Apple"

        known_brands = (
            "Samsung", "Vivo", "Oppo", "OnePlus",
            "Realme", "Xiaomi", "Redmi", "Poco",
            "Google", "Motorola", "Nothing", "iQOO",
            "Infinix", "Tecno", "Apple",
        )

        for brand in known_brands:
            if re.match(rf"^{re.escape(brand)}\b", name, re.I):
                return brand

        return name.split()[0] if name else None

    @staticmethod
    def _extract_colour(product_name):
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

            if re.search(r"\b\d+\s*\+\s*\d+\b", part):
                continue

            return part

        return None

    @staticmethod
    def _extract_review_count(card):
        rating = card.select_one(".rating")

        if not rating:
            return None

        match = re.search(
            r"\((\d+)\s+reviews?\)",
            rating.get_text(" ", strip=True),
            re.I,
        )

        return int(match.group(1)) if match else None

    @staticmethod
    def _normalize_url(url):
        parsed = urlparse(url)

        return (
            f"{parsed.scheme}://{parsed.netloc}"
            f"{parsed.path.rstrip('/')}"
        )

    def _get_catalogue_products(self, model):
        response = self.session.get(
            self.CATEGORY_URL,
            timeout=self.REQUEST_TIMEOUT,
        )
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "lxml")

        requested_model = ProductNormalizer.normalize_model_key(model)

        if not requested_model:
            return []

        matched_products = []
        seen_urls = set()

        for card in soup.select(".box_arrivals"):
            name_element = card.select_one(".name_arrivals")

            if not name_element:
                continue

            product_name = name_element.get_text(" ", strip=True)

            if not product_name:
                continue

            candidate_model = ProductNormalizer.normalize_model_key(
                product_name
            )

            if candidate_model != requested_model:
                continue

            anchor = card.select_one(
                'a[href*="/product_detail/"]'
            )

            if not anchor:
                continue

            product_url = urljoin(
                self.CATEGORY_URL,
                anchor.get("href", ""),
            )

            parsed = urlparse(product_url)

            if parsed.netloc.lower() not in self.ALLOWED_HOSTS:
                continue

            normalized_url = self._normalize_url(product_url)

            if normalized_url in seen_urls:
                continue

            seen_urls.add(normalized_url)

            image = card.select_one("img.img_arrivals")
            image_url = None

            if image:
                image_src = image.get("src") or image.get("data-src")
                if image_src:
                    image_url = urljoin(self.CATEGORY_URL, image_src)

            mrp_element = card.find("del")
            mrp = self._extract_price(mrp_element)

            selling_price = None

            for span in card.find_all("span"):
                if span.find("del"):
                    continue

                selling_price = self._extract_price(span)

                if selling_price is not None:
                    break

            matched_products.append({
                "product_name": product_name,
                "product_url": normalized_url,
                "image_url": image_url,
                "mrp": mrp,
                "selling_price": selling_price,
                "review_count": self._extract_review_count(card),
            })

            if len(matched_products) >= self.MAX_PRODUCTS_PER_SEARCH:
                break

        return matched_products

    def search(self, model, storage_gb=None, colour=None):
        try:
            catalogue_products = self._get_catalogue_products(model)
        except requests.RequestException:
            logger.exception("SS Mobile catalogue request failed")
            raise

        results = []

        for item in catalogue_products:
            product_name = item["product_name"]

            storage = ProductNormalizer.extract_storage(product_name)
            product_colour = self._extract_colour(product_name)

            if storage_gb is not None and storage != storage_gb:
                continue

            if (
                colour
                and ProductNormalizer.normalize_colour(product_colour)
                != ProductNormalizer.normalize_colour(colour)
            ):
                continue

            results.append(
                ScrapedProduct(
                    product_name=product_name,
                    product_url=item["product_url"],
                    source=self.retailer.name,
                    retailer_product_id=(
                        item["product_url"].rstrip("/").split("/")[-1]
                    ),
                    brand=self._extract_brand(product_name),
                    model=product_name,
                    storage_gb=storage,
                    colour=product_colour,
                    image_url=item["image_url"],
                    seller="SS Mobile",
                    currency="INR",
                    mrp=item["mrp"],
                    selling_price=item["selling_price"],
                    availability="unknown",
                    review_count=item["review_count"],
                    emi_available=False,
                )
            )

        return results
