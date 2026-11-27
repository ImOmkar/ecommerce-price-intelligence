import json
from unittest.mock import MagicMock

from app.scrapers.reliance_digital import RelianceDigitalScraper


def create_scraper():
    scraper = RelianceDigitalScraper.__new__(RelianceDigitalScraper)
    scraper.retailer = MagicMock()
    scraper.retailer.name = "Reliance Digital"
    scraper.session = MagicMock()
    return scraper


def make_product_html(rating="0", review_count="0"):
    product = {
        "@context": "https://schema.org",
        "@type": "Product",
        "name": "Vivo T5x 5G 128 GB, 8 GB RAM, Star Silver, Mobile Phone",
        "brand": {
            "@type": "Brand",
            "name": "VIVO"
        },
        "image": "https://example.com/vivo.jpg",
        "offers": {
            "@type": "Offer",
            "priceCurrency": "INR",
            "price": "30999",
            "availability": "https://schema.org/InStock"
        },
        "aggregateRating": {
            "@type": "AggregateRating",
            "ratingValue": rating,
            "reviewCount": review_count
        }
    }

    return f"""
    <html>
        <head>
            <script type="application/ld+json">
                {json.dumps(product)}
            </script>
        </head>
        <body></body>
    </html>
    """


def parse_test_product(scraper, html):
    response = MagicMock()
    response.text = html
    response.url = (
        "https://www.reliancedigital.in/product/"
        "vivo-t5x-128-gb-mobile-phone-9989698"
    )
    response.raise_for_status.return_value = None

    scraper.session.get.return_value = response

    return scraper.parse_product_page(response.url)


def test_zero_rating_and_reviews_are_normalized_to_none():
    scraper = create_scraper()

    product = parse_test_product(
        scraper,
        make_product_html(rating="0", review_count="0")
    )

    assert product.rating is None
    assert product.review_count is None


def test_valid_rating_and_review_count_are_preserved():
    scraper = create_scraper()

    product = parse_test_product(
        scraper,
        make_product_html(rating="4.5", review_count="125")
    )

    assert product.rating == 4.5
    assert product.review_count == 125


def test_product_price_and_availability_are_still_extracted():
    scraper = create_scraper()

    product = parse_test_product(
        scraper,
        make_product_html(rating="4.5", review_count="125")
    )

    assert product.selling_price == 30999.0
    assert product.availability == "in_stock"
    assert product.storage_gb == 128
    assert product.brand == "VIVO"
