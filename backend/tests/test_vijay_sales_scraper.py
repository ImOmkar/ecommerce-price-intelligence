import json
from unittest.mock import MagicMock

from app.scrapers.vijay_sales import VijaySalesScraper


def create_scraper():
    scraper = VijaySalesScraper.__new__(VijaySalesScraper)
    scraper.retailer = MagicMock()
    scraper.retailer.name = "Vijay Sales"
    scraper.session = MagicMock()
    return scraper


def make_response(html, url="https://www.vijaysales.com/test/p"):
    response = MagicMock()
    response.text = html
    response.url = url
    response.raise_for_status.return_value = None
    return response


def product_json(availability="https://schema.org/InStock", price="30999"):
    return {
        "@context": "https://schema.org",
        "@type": "Product",
        "name": "vivo T5x 5G (8GB RAM, 128GB Storage) | Satin Silver",
        "sku": "260673",
        "brand": {
            "@type": "Brand",
            "name": "Vivo",
        },
        "offers": {
            "@type": "AggregateOffer",
            "priceCurrency": "INR",
            "price": price,
            "lowPrice": price,
            "availability": availability,
        },
    }


def make_product_html(data, extra_body=""):
    return f"""
    <html>
        <head>
            <script type="application/ld+json">
                {json.dumps(data)}
            </script>
        </head>
        <body>
            <h1>vivo T5x 5G (8GB RAM, 128GB Storage) | Satin Silver</h1>
            {extra_body}
        </body>
    </html>
    """


def test_jsonld_extracts_price_and_in_stock_availability():
    scraper = create_scraper()
    from bs4 import BeautifulSoup

    html = make_product_html(product_json())
    soup = BeautifulSoup(html, "lxml")

    data = scraper._extract_jsonld_product(soup)

    assert data["price"] == 30999.0
    assert data["availability"] == "in_stock"


def test_jsonld_extracts_out_of_stock_availability():
    scraper = create_scraper()
    from bs4 import BeautifulSoup

    html = make_product_html(
        product_json("https://schema.org/OutOfStock")
    )
    soup = BeautifulSoup(html, "lxml")

    data = scraper._extract_jsonld_product(soup)

    assert data["availability"] == "out_of_stock"


def test_parse_product_uses_jsonld_price_and_availability_fallback():
    scraper = create_scraper()

    product_url = (
        "https://www.vijaysales.com/p/P254371/260673/"
        "vivo-t5x-5g-8gb-ram-128gb-storage"
    )

    html = make_product_html(product_json())

    scraper.session.get.return_value = make_response(
        html,
        product_url,
    )

    product = scraper.parse_product_page(product_url)

    assert product.product_name.startswith("vivo T5x 5G")
    assert product.brand == "vivo"
    assert product.storage_gb == 128
    assert product.colour == "Satin Silver"
    assert product.selling_price == 30999.0
    assert product.availability == "in_stock"
    assert product.retailer_product_id == "P254371"
    assert product.source == "Vijay Sales"
    assert product.scraped_at is not None


def test_css_price_and_availability_take_priority_over_jsonld():
    scraper = create_scraper()

    product_url = (
        "https://www.vijaysales.com/p/P254371/260673/vivo-t5x"
    )

    html = make_product_html(
        product_json(
            availability="https://schema.org/OutOfStock",
            price="25000",
        ),
        extra_body="""
            <span class="product__price--vsp">₹27,999</span>
            <span class="product__price--mrp">₹30,999</span>
            <span class="instock__text">In Stock</span>
        """,
    )

    scraper.session.get.return_value = make_response(
        html,
        product_url,
    )

    product = scraper.parse_product_page(product_url)

    assert product.selling_price == 27999.0
    assert product.mrp == 30999.0
    assert product.availability == "in_stock"


def test_parse_product_uses_jsonld_price_when_css_price_missing():
    scraper = create_scraper()

    product_url = (
        "https://www.vijaysales.com/p/P254371/260673/vivo-t5x"
    )

    html = make_product_html(product_json())

    scraper.session.get.return_value = make_response(
        html,
        product_url,
    )

    product = scraper.parse_product_page(product_url)

    assert product.selling_price == 30999.0
    assert product.availability == "in_stock"
    assert product.currency == "INR"



def test_preorder_deposit_is_not_used_as_selling_price():
    scraper = create_scraper()

    product_url = (
        "https://www.vijaysales.com/p/P263363/263363/vivo-x500"
    )

    preorder_data = product_json(
        availability="https://schema.org/PreOrder",
        price="5000",
    )

    html = make_product_html(
        preorder_data,
        extra_body="""
            <p class="product__price--vsp offer d-none">
                VSP <span>₹5000</span>
            </p>
            <p class="product__price--price offer"
               data-final-price="null"></p>
            <p class="product__price--price"
               data-final-price="5000">₹5000</p>
            <span class="product__price--mrp">MRP ₹169999</span>
        """,
    )

    scraper.session.get.return_value = make_response(
        html,
        product_url,
    )

    product = scraper.parse_product_page(product_url)

    assert product.selling_price is None
    assert product.mrp == 169999.0


def test_actual_data_final_price_is_used_instead_of_mrp():
    scraper = create_scraper()

    product_url = (
        "https://www.vijaysales.com/p/P263369/263368/vivo-x500-pro"
    )

    html = make_product_html(
        product_json(price="199999"),
        extra_body="""
            <p class="product__price--price offer"
               data-final-price="null"></p>
            <p class="product__price--price"
               data-final-price="149999">₹149999</p>
            <span class="product__price--mrp">MRP ₹199999</span>
        """,
    )

    scraper.session.get.return_value = make_response(
        html,
        product_url,
    )

    product = scraper.parse_product_page(product_url)

    assert product.selling_price == 149999.0
    assert product.mrp == 199999.0