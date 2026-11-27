import json
from unittest.mock import MagicMock

from app.scrapers.poorvika import PoorvikaScraper


def create_scraper():
    scraper = PoorvikaScraper.__new__(PoorvikaScraper)
    scraper.retailer = MagicMock()
    scraper.retailer.name = "Poorvika"
    scraper.session = MagicMock()
    return scraper


def make_response(text, url="https://www.poorvika.com/test/p"):
    response = MagicMock()
    response.text = text
    response.url = url
    response.raise_for_status.return_value = None
    return response


def product_json():
    return {
        "@context": "https://schema.org",
        "@type": "Product",
        "name": "Vivo T5x 5G ( Flame Red, 6GB-128GB )",
        "sku": "1132987",
        "brand": {
            "@type": "Brand",
            "name": "Vivo",
        },
        "image": [
            "https://img.poorvika.com/common/NoImageAvailable.jpg"
        ],
        "offers": {
            "@type": "Offer",
            "price": 27999,
            "priceCurrency": "INR",
            "availability": "https://schema.org/InStock",
        },
    }


def test_catalogue_extracts_matching_products_and_removes_promotion_text():
    scraper = create_scraper()

    html = """
    <html>
        <body>
            <a href="/vivo-t5x-5g-flame-red-6gb-128gb/p"></a>
            <a href="/vivo-t5x-5g-flame-red-6gb-128gb/p">
                Vivo T5x 5G ( Flame Red, 6GB-128GB )
                ( Flame Red, 6GB-128GB )
                Pre Book : ? 27,999 ? 45,999 39 % OFF
            </a>
            <a href="/vivo-t5x-5g-cosmic-green-8gb-256gb/p">
                Vivo T5x 5G ( Cosmic Green, 8GB-256GB )
            </a>
            <a href="/oppo-find-x10-256gb/p">
                Oppo Find X10 ( Black, 8GB-256GB )
            </a>
        </body>
    </html>
    """

    scraper.session.get.return_value = make_response(html)

    products = scraper._get_catalogue_products("Vivo T5x")

    assert len(products) == 2
    assert products[0]["product_name"] == (
        "Vivo T5x 5G ( Flame Red, 6GB-128GB )"
    )
    assert products[0]["product_url"].endswith(
        "/vivo-t5x-5g-flame-red-6gb-128gb/p"
    )


def test_scrape_product_extracts_json_ld_and_visible_availability():
    scraper = create_scraper()

    product_data = product_json()
    html = f"""
    <html>
        <head>
            <script type="application/ld+json">
                {json.dumps(product_data)}
            </script>
        </head>
        <body>
            <div class="main-detail_product_detail__zLRQf">
                Delivery Options: Currently Out Of Stock
            </div>
        </body>
    </html>
    """

    product_url = (
        "https://www.poorvika.com/"
        "vivo-t5x-5g-flame-red-6gb-128gb/p"
    )

    scraper.session.get.return_value = make_response(
        html,
        product_url,
    )

    product = scraper._scrape_product({
        "product_name": "Vivo T5x 5G ( Flame Red, 6GB-128GB )",
        "product_url": product_url,
    })

    assert product is not None
    assert product.product_name == (
        "Vivo T5x 5G ( Flame Red, 6GB-128GB )"
    )
    assert product.brand == "Vivo"
    assert product.retailer_product_id == "1132987"
    assert product.storage_gb == 128
    assert product.colour == "Flame Red"
    assert product.selling_price == 27999.0
    assert product.currency == "INR"
    assert product.availability == "out_of_stock"
    assert product.image_url is None
    assert product.source == "Poorvika"


def test_search_applies_storage_and_colour_filters():
    scraper = create_scraper()

    product_url = (
        "https://www.poorvika.com/"
        "vivo-t5x-5g-flame-red-6gb-128gb/p"
    )

    catalogue_html = f"""
    <html>
        <body>
            <a href="{product_url}">
                Vivo T5x 5G ( Flame Red, 6GB-128GB )
            </a>
        </body>
    </html>
    """

    product_html = f"""
    <html>
        <head>
            <script type="application/ld+json">
                {json.dumps(product_json())}
            </script>
        </head>
        <body>
            <div class="main-detail_product_detail__zLRQf">
                Currently Out Of Stock
            </div>
        </body>
    </html>
    """

    scraper.session.get.side_effect = [
        make_response(catalogue_html),
        make_response(product_html, product_url),
    ]

    products = scraper.search(
        model="Vivo T5x",
        storage_gb=128,
        colour="Flame Red",
    )

    assert len(products) == 1
    assert products[0].storage_gb == 128
    assert products[0].colour == "Flame Red"


def test_search_returns_no_products_when_variant_does_not_match():
    scraper = create_scraper()

    product_url = (
        "https://www.poorvika.com/"
        "vivo-t5x-5g-flame-red-6gb-128gb/p"
    )

    catalogue_html = f"""
    <html>
        <body>
            <a href="{product_url}">
                Vivo T5x 5G ( Flame Red, 6GB-128GB )
            </a>
        </body>
    </html>
    """

    product_html = f"""
    <html>
        <head>
            <script type="application/ld+json">
                {json.dumps(product_json())}
            </script>
        </head>
        <body>
            <div class="main-detail_product_detail__zLRQf">
                Currently Out Of Stock
            </div>
        </body>
    </html>
    """

    scraper.session.get.side_effect = [
        make_response(catalogue_html),
        make_response(product_html, product_url),
    ]

    products = scraper.search(
        model="Vivo T5x",
        storage_gb=256,
        colour="Flame Red",
    )

    assert products == []


def test_scrape_product_returns_none_without_product_json_ld():
    scraper = create_scraper()

    scraper.session.get.return_value = make_response(
        "<html><body>No structured product data</body></html>"
    )

    product = scraper._scrape_product({
        "product_name": "Vivo T5x",
        "product_url": "https://www.poorvika.com/test/p",
    })

    assert product is None




def test_visible_out_of_stock_overrides_json_ld_in_stock():
    scraper = create_scraper()

    product_data = product_json()
    product_data["offers"]["availability"] = (
        "https://schema.org/InStock"
    )

    html = f"""
    <html>
        <head>
            <script type="application/ld+json">
                {json.dumps(product_data)}
            </script>
        </head>
        <body>
            <div class="delivery-option_delivery_option__2ZEca">
                <div>Currently Out Of Stock</div>
            </div>
        </body>
    </html>
    """

    product_url = "https://www.poorvika.com/test/p"

    scraper.session.get.return_value = make_response(
        html,
        product_url,
    )

    product = scraper._scrape_product({
        "product_name": "Vivo T5x 5G",
        "product_url": product_url,
    })

    assert product is not None
    assert product.availability == "out_of_stock"


def test_visible_in_stock_overrides_json_ld_out_of_stock():
    scraper = create_scraper()

    product_data = product_json()
    product_data["offers"]["availability"] = (
        "https://schema.org/OutOfStock"
    )

    html = f"""
    <html>
        <head>
            <script type="application/ld+json">
                {json.dumps(product_data)}
            </script>
        </head>
        <body>
            <div class="main-detail_product_detail__zLRQf">
                <div>Currently In Stock</div>
            </div>
        </body>
    </html>
    """

    product_url = "https://www.poorvika.com/test/p"

    scraper.session.get.return_value = make_response(
        html,
        product_url,
    )

    product = scraper._scrape_product({
        "product_name": "Vivo T5x 5G",
        "product_url": product_url,
    })

    assert product is not None
    assert product.availability == "in_stock"
