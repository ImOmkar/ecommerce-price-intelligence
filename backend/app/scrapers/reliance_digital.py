
import json
import logging
import re
import time
import threading
from time import monotonic
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

from app.scrapers.base_scraper import BaseScraper
from app.scrapers.schemas import ScrapedProduct
from app.services.product_normalizer import ProductNormalizer


logger = logging.getLogger(__name__)


class RelianceDigitalScraper(BaseScraper):

    BASE_URL = "https://www.reliancedigital.in"
    SITEMAP_INDEX_URL = f"{BASE_URL}/sitemap.xml"

    REQUEST_TIMEOUT = 20
    REQUEST_DELAY = 1 
    MAX_PRODUCTS_PER_SEARCH = 10
    
    PRODUCT_URL_CACHE_TTL_SECONDS = 60 * 60

    _product_urls_cache = {}
    _product_urls_cache_lock = threading.Lock()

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

    
    def _get_product_sitemap_urls(self):
        """Discover product sitemap pages from the sitemap index."""
        response = self.session.get(
            self.SITEMAP_INDEX_URL,
            timeout=self.REQUEST_TIMEOUT
        )
        response.raise_for_status()

        soup = BeautifulSoup(response.content, "xml")

        sitemap_urls = []

        for location in soup.find_all("loc"):
            url = location.get_text(strip=True)

            if (
                url.startswith(self.BASE_URL + "/sitemap/products/")
                and url.endswith("/page.sitemap.xml")
                and "?" not in url
            ):
                sitemap_urls.append(url)

        return list(dict.fromkeys(sitemap_urls))

    
    def _get_product_urls(self, force_refresh=False):
        """Return product URLs using a shared, time-limited cache."""
        cache_key = self.SITEMAP_INDEX_URL
        current_time = monotonic()

        with self._product_urls_cache_lock:
            cached_entry = self._product_urls_cache.get(cache_key)

            if (
                not force_refresh
                and cached_entry
                and cached_entry["expires_at"] > current_time
            ):
                logger.info(
                    "Using cached Reliance Digital product URLs: %s",
                    len(cached_entry["urls"])
                )
                return list(cached_entry["urls"])

            sitemap_urls = self._get_product_sitemap_urls()

            logger.info(
                "Discovered %s Reliance Digital product sitemaps",
                len(sitemap_urls)
            )

            product_urls = []

            for index, sitemap_url in enumerate(sitemap_urls):
                try:
                    response = self.session.get(
                        sitemap_url,
                        timeout=self.REQUEST_TIMEOUT
                    )
                    response.raise_for_status()

                    soup = BeautifulSoup(response.content, "xml")

                    for location in soup.find_all("loc"):
                        url = location.get_text(strip=True)

                        if (
                            url.startswith(self.BASE_URL + "/product/")
                            and "?" not in url
                        ):
                            product_urls.append(url)

                    logger.info(
                        "Processed sitemap %s/%s",
                        index + 1,
                        len(sitemap_urls)
                    )

                except requests.RequestException:
                    logger.exception(
                        "Failed to read Reliance Digital sitemap: %s",
                        sitemap_url
                    )

                if index < len(sitemap_urls) - 1:
                    time.sleep(self.REQUEST_DELAY)

            product_urls = list(dict.fromkeys(product_urls))

            # Do not cache an empty result. A later request can retry discovery.
            if product_urls:
                self._product_urls_cache[cache_key] = {
                    "urls": list(product_urls),
                    "expires_at": (
                        monotonic() + self.PRODUCT_URL_CACHE_TTL_SECONDS
                    ),
                }

            return product_urls


    @staticmethod
    def _extract_jsonld_product(soup):
        def find_product(data):
            if isinstance(data, list):
                for item in data:
                    result = find_product(item)
                    if result:
                        return result

            elif isinstance(data, dict):
                schema_type = data.get("@type")

                if (
                    schema_type == "Product"
                    or (
                        isinstance(schema_type, list)
                        and "Product" in schema_type
                    )
                ):
                    return data

                for value in data.values():
                    if isinstance(value, (dict, list)):
                        result = find_product(value)
                        if result:
                            return result

            return None

        for script in soup.find_all(
            "script",
            type="application/ld+json"
        ):
            try:
                data = json.loads(
                    script.string or script.get_text()
                )
                product = find_product(data)

                if product:
                    return product

            except (json.JSONDecodeError, TypeError):
                logger.warning(
                    "Unable to parse Reliance Digital JSON-LD"
                )

        return None

    @staticmethod
    def _extract_price(value):
        if value is None:
            return None

        try:
            return float(re.sub(r"[^\d.]", "", str(value)))
        except (ValueError, TypeError):
            return None

    @staticmethod
    def _extract_product_id(product_url):
        path_parts = [
            part
            for part in urlparse(product_url).path.split("/")
            if part
        ]

        return path_parts[-1] if path_parts else None

    @staticmethod
    def _extract_colour(product_name):
        if not product_name:
            return None

        match = re.search(
            r",\s*([^,]+),\s*Mobile Phone",
            product_name,
            re.IGNORECASE
        )

        return match.group(1).strip() if match else None

    @staticmethod
    def _extract_availability(offer):
        availability = str(
            offer.get("availability", "")
        ).lower()

        if "instock" in availability:
            return "in_stock"

        if "outofstock" in availability:
            return "out_of_stock"

        return "unknown"

    def parse_product_page(self, product_url):
        response = self.session.get(
            product_url,
            timeout=self.REQUEST_TIMEOUT
        )
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "lxml")

        product = self._extract_jsonld_product(soup)

        if not product:
            logger.warning(
                "Product JSON-LD not found: %s",
                product_url
            )
            return None

        product_name = product.get("name", "").strip()

        brand_data = product.get("brand")
        brand = (
            brand_data.get("name")
            if isinstance(brand_data, dict)
            else brand_data
        )

        offer = product.get("offers") or {}

        if isinstance(offer, list):
            offer = offer[0] if offer else {}

        selling_price = self._extract_price(
            offer.get("price")
        )

        image = product.get("image")

        if isinstance(image, list):
            image = image[0] if image else None

        description = product.get("description", "")

        storage_gb = ProductNormalizer.extract_storage(
            f"{product_name} {description}"
        )
        
        rating_value = self._extract_price(
            (product.get("aggregateRating") or {}).get(
                "ratingValue"
            )
        )

        review_count = self._extract_price(
            (product.get("aggregateRating") or {}).get(
                "reviewCount"
            )
        )

        if rating_value is not None and rating_value <= 0:
            rating_value = None

        if review_count is not None and review_count <= 0:
            review_count = None

        return ScrapedProduct(
            product_name=product_name,
            product_url=response.url,
            source=self.retailer.name,
            retailer_product_id=(
                str(product.get("productID"))
                if product.get("productID") is not None
                else self._extract_product_id(response.url)
            ),
            brand=brand,
            model=product_name,
            storage_gb=storage_gb,
            colour=self._extract_colour(product_name),
            image_url=image,
            currency=offer.get("priceCurrency", "INR"),
            mrp=None,
            selling_price=selling_price,
            availability=self._extract_availability(offer),
            rating=rating_value,
            review_count=int(review_count) if review_count is not None else None,
            scraped_at=None
        )

    def search(self, model, storage_gb=None, colour=None):
        product_urls = self._get_product_urls()

        model_tokens = re.findall(
            r"[a-z0-9]+",
            model.lower()
        )

        matching_urls = []

        for url in product_urls:
            slug = urlparse(url).path.split("/")[-1]
            searchable_text = slug.replace("-", " ").lower()

            if all(token in searchable_text for token in model_tokens):
                matching_urls.append(url)

        results = []

        selected_urls = matching_urls[:self.MAX_PRODUCTS_PER_SEARCH]

        for index, url in enumerate(selected_urls):
            try:
                product = self.parse_product_page(url)

                if not product:
                    continue

                if (
                    storage_gb is not None
                    and product.storage_gb != storage_gb
                ):
                    continue

                if colour:
                    product_colour = (product.colour or "").lower()

                    if colour.lower() not in product_colour:
                        continue

                results.append(product)

            except requests.RequestException:
                logger.exception(
                    "Reliance Digital request failed: %s",
                    url
                )

            except Exception:
                logger.exception(
                    "Failed to parse Reliance Digital product: %s",
                    url
                )

            if index < len(selected_urls) - 1:
                time.sleep(self.REQUEST_DELAY)

        return results
