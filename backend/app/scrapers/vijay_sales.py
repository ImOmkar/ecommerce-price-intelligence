
from itertools import product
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
    
    GRAPHQL_URL = "https://vsprod.vijaysales.com/graphql/graphql"

    GRAPHQL_HEADERS = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "Origin": "https://www.vijaysales.com",
        "Referer": "https://www.vijaysales.com/",
        "store": "vijay_sales",
    }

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

    def _extract_landing_page_products(self, soup, page_url):
        products = []

        for card in soup.select(".product-card"):
            link = card.select_one("a.product-card__link[href]")

            if not link:
                continue

            product_url = urljoin(page_url, link.get("href"))

            name_element = card.select_one(
                ".product-name, .product-fullname"
            )

            name = (
                name_element.get_text(" ", strip=True)
                if name_element
                else ""
            )

            if not name:
                image = card.select_one("img.product__image")
                name = image.get("alt", "") if image else ""

            if not name:
                continue

            child_sku = card.get("data-child-sku")

            stock_element = card.select_one(".product-stock")
            stock_text = (
                stock_element.get_text(" ", strip=True).lower()
                if stock_element
                else ""
            )

            if "out of stock" in stock_text:
                availability = "out_of_stock"
            elif card.select_one("[data-instock]"):
                availability = "in_stock"
            else:
                availability = "unknown"

            products.append({
                "name": name,
                "url": product_url,
                "retailer_product_id": child_sku,
                "availability": availability,
            })

        unique_products = {}

        for product in products:
            product_key = product["retailer_product_id"]

            if product_key and product_key not in unique_products:
                unique_products[product_key] = product

        return list(unique_products.values())
    
    
    def _extract_landing_page_urls(self, soup, model_tokens):
        landing_pages = []

        for link in soup.find_all("a", href=True):
            href = link["href"]

            if "/sale/" not in href.lower():
                continue

            searchable_text = (
                f"{link.get_text(' ', strip=True)} {href}"
            ).lower().replace("-", " ")

            if all(token in searchable_text for token in model_tokens):
                landing_pages.append(urljoin(self.BASE_URL, href))

        return list(dict.fromkeys(landing_pages))

    # def search(self, model, storage_gb=None, colour=None):
    #     response = self.session.get(
    #         self.CATEGORY_URL,
    #         timeout=20
    #     )
    #     response.raise_for_status()

    #     soup = BeautifulSoup(response.text, "lxml")
    #     category_products = self._extract_category_products(soup)

    #     model_tokens = re.findall(r"[a-z0-9]+", model.lower())

    #     matching_products = []

    #     for product in category_products:
    #         url_slug = urlparse(product["url"]).path.rstrip("/").split("/")[-1]
    #         searchable_text = (
    #             f"{product['name']} {url_slug}"
    #         ).lower().replace("-", " ")

    #         if all(token in searchable_text for token in model_tokens):
    #             matching_products.append(product)

    #     results = []

    #     for index, product in enumerate(
    #         matching_products[:self.MAX_PRODUCTS_PER_SEARCH]
    #     ):
    #         try:
    #             parsed_product = self.parse_product_page(product["url"])

    #             if not parsed_product:
    #                 continue

    #             if storage_gb is not None:
    #                 if parsed_product.storage_gb != storage_gb:
    #                     continue

    #             if colour:
    #                 product_colour = (parsed_product.colour or "").lower()

    #                 if colour.lower() not in product_colour:
    #                     continue

    #             results.append(parsed_product)

    #         except Exception:
    #             logger.exception(
    #                 "Failed to parse Vijay Sales product: %s",
    #                 product["url"]
    #             )

    #         if index < len(matching_products[:self.MAX_PRODUCTS_PER_SEARCH]) - 1:
    #             time.sleep(self.REQUEST_DELAY)

    #     return results
    
    
    def _search_graphql_products(self, model):
        query = """
        query ($search: String!) {
            products(search: $search) {
                items {
                    id
                    sku
                    name
                    parent_sku
                    custom_parent_sku
                    product_url
                    prod_url
                    stock_status
                }
            }
        }
        """

        payload = {
            "query": query,
            "variables": {"search": model},
        }

        try:
            response = self.session.post(
                self.GRAPHQL_URL,
                headers={
                    "User-Agent": "Mozilla/5.0",
                    **self.GRAPHQL_HEADERS,
                },
                json=payload,
                timeout=self.REQUEST_TIMEOUT,
            )
            response.raise_for_status()

            data = response.json()
            products = data.get("data", {}).get("products", {}).get("items", [])

            results = []

            for item in products:
                product_url = item.get("product_url")

                if not product_url and item.get("prod_url"):
                    product_url = urljoin(self.BASE_URL, item["prod_url"])

                if not product_url:
                    continue

                # Skip parent product URLs; only variant URLs are valid.
                path_parts = [
                    part for part in urlparse(product_url).path.split("/")
                    if part
                ]

                try:
                    product_index = path_parts.index("p")
                    variant_sku = path_parts[product_index + 2]
                except (ValueError, IndexError):
                    continue

                if not variant_sku.isdigit():
                    continue

                stock_status = item.get("stock_status")

                availability = {
                    "IN_STOCK": "in_stock",
                    "OUT_OF_STOCK": "out_of_stock",
                }.get(stock_status, "unknown")

                results.append({
                    "name": item.get("name", ""),
                    "url": product_url,
                    "retailer_product_id": (
                        item.get("parent_sku")
                        or item.get("custom_parent_sku")
                        or item.get("sku")
                    ),
                    "availability": availability,
                })

            return results

        except (requests.RequestException, ValueError, TypeError, AttributeError) as exc:
            logger.warning("Vijay Sales GraphQL search failed: %s", exc)
            return []
    
    
    
    def search(self, model, storage_gb=None, colour=None):
        model_tokens = re.findall(r"[a-z0-9]+", model.lower())

        # Primary discovery: Vijay Sales GraphQL API.
        graphql_products = self._search_graphql_products(model)

        discovered_products = {
            self._get_product_key(product["url"]): product
            for product in graphql_products
        }

        def find_matching_products(products):
            matching = []

            for product in products.values():
                url_slug = (
                    urlparse(product["url"])
                    .path.rstrip("/")
                    .split("/")[-1]
                )

                searchable_text = (
                    f"{product.get('name', '')} {url_slug}"
                ).lower().replace("-", " ")

                if all(token in searchable_text for token in model_tokens):
                    matching.append(product)

            return matching

        matching_products = find_matching_products(discovered_products)

        # Fallback: existing category and landing-page discovery.
        if not matching_products:
            response = self.session.get(
                self.CATEGORY_URL,
                timeout=self.REQUEST_TIMEOUT
            )
            response.raise_for_status()

            soup = BeautifulSoup(response.text, "lxml")

            category_products = self._extract_category_products(soup)

            landing_page_urls = self._extract_landing_page_urls(
                soup,
                model_tokens
            )

            discovered_products = {
                self._get_product_key(product["url"]): product
                for product in category_products
            }

            for landing_page_url in landing_page_urls:
                try:
                    landing_response = self.session.get(
                        landing_page_url,
                        timeout=self.REQUEST_TIMEOUT
                    )
                    landing_response.raise_for_status()

                    landing_soup = BeautifulSoup(
                        landing_response.text,
                        "lxml"
                    )

                    landing_products = self._extract_landing_page_products(
                        landing_soup,
                        landing_page_url
                    )

                    for product in landing_products:
                        product_key = self._get_product_key(product["url"])

                        discovered_products.setdefault(
                            product_key,
                            product
                        )

                except Exception:
                    logger.exception(
                        "Failed to discover Vijay Sales landing page: %s",
                        landing_page_url
                    )

            matching_products = find_matching_products(discovered_products)

        results = []

        products_to_parse = matching_products[:self.MAX_PRODUCTS_PER_SEARCH]

        for index, product in enumerate(products_to_parse):
            try:
                parsed_product = self.parse_product_page(product["url"])

                if parsed_product:
                    if product.get("retailer_product_id"):
                        parsed_product.retailer_product_id = (
                            product["retailer_product_id"]
                        )

                    if product.get("availability") not in (None, "unknown"):
                        parsed_product.availability = product["availability"]

                if not parsed_product:
                    continue

                if storage_gb is not None:
                    if parsed_product.storage_gb != storage_gb:
                        continue

                if colour:
                    product_colour = (
                        parsed_product.colour or ""
                    ).lower()

                    if colour.lower() not in product_colour:
                        continue

                results.append(parsed_product)

            except Exception:
                logger.exception(
                    "Failed to parse Vijay Sales product: %s",
                    product["url"]
                )

            if index < len(products_to_parse) - 1:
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

        for node in [element, *element.parents]:
            classes = node.get("class", [])

            if (
                "d-none" in classes
                or "hidden" in classes
                or node.get("aria-hidden") == "true"
            ):
                return False

        return True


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
    
    
    
    @staticmethod
    def _extract_jsonld_product(soup):
        """Extract product pricing and availability from JSON-LD."""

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

                if "Product" in schema_type and data.get("offers"):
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
            except (json.JSONDecodeError, TypeError):
                continue

            product = find_product(data)

            if not product:
                continue

            offers = product.get("offers")

            if isinstance(offers, list):
                offers = offers[0] if offers else {}

            if not isinstance(offers, dict):
                offers = {}

            availability_url = str(
                offers.get("availability", "")
            ).lower()

            is_preorder = (
                "preorder" in availability_url
                or "pre-order" in availability_url
            )

            price = offers.get("price")

            if price is None:
                price = offers.get("lowPrice")

            try:
                price = float(price) if price is not None else None
            except (TypeError, ValueError):
                price = None

            if is_preorder:
                price = None
                availability = "unknown"
            elif "instock" in availability_url:
                availability = "in_stock"
            elif "outofstock" in availability_url:
                availability = "out_of_stock"
            else:
                availability = "unknown"

            return {
                "availability": availability,
                "price": price,
                "is_preorder": is_preorder,
            }

        return {}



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

        jsonld_data = self._extract_jsonld_product(soup)

        availability = self._extract_availability(soup)

        if availability == "unknown":
            availability = jsonld_data.get("availability", "unknown")

        # Product name
        heading = soup.find("h1")
        product_name = (
            heading.get_text(" ", strip=True)
            if heading
            else soup.title.get_text(" ", strip=True)
            if soup.title
            else ""
        )

        # Extract colour
        colour = None

        colour_match = re.search(
            r"\((?:[^)]*,\s*)([^,()]+)\)\s*$",
            product_name
        )

        if colour_match:
            colour = colour_match.group(1).strip()
        else:
            colour_match = re.search(
                r"\|\s*([^|]+)\s*$",
                product_name
            )

            if colour_match:
                colour = colour_match.group(1).strip()

        # Extract actual selling price.
        # Never use pre-booking deposits as product prices.
        selling_price = None

        if not jsonld_data.get("is_preorder", False):

            # Prefer valid data-final-price from visible price elements.
            for element in soup.select(
                ".product__price--price[data-final-price]"
            ):
                if not self._is_visible(element):
                    continue

                value = element.get("data-final-price")

                try:
                    selling_price = float(value)
                    break
                except (TypeError, ValueError):
                    continue

            # Backward compatibility with visible VSP price markup.
            if selling_price is None:
                selling_element = soup.select_one(
                    ".product__price--vsp"
                )

                if self._is_visible(selling_element):
                    selling_price = self._extract_price(
                        selling_element
                    )

            # JSON-LD fallback for normal products only.
            if selling_price is None:
                selling_price = jsonld_data.get("price")

        # Extract MRP separately.
        mrp = None

        for mrp_element in soup.select(".product__price--mrp"):
            mrp = self._extract_price(mrp_element)
            if mrp is not None:
                break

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

        # Extract storage
        storage_gb = ProductNormalizer.extract_storage(
            product_name
        )

        # Extract brand
        brand = product_name.split()[0] if product_name else None

        # EMI availability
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
            retailer_product_id=self._extract_retailer_product_id(
                response.url
            ),
            scraped_at=None
        )
