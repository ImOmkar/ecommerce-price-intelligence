
from app.scrapers.schemas import ScrapedProduct
from app.services.comparison_service import ComparisonService


def make_product(source, price, availability="in_stock"):
    return ScrapedProduct(
        product_name=(
            "OPPO Reno16c 256 GB, 8 GB RAM, Stellar Purple, Mobile Phone"
        ),
        product_url=f"https://example.com/{source}",
        source=source,
        brand="OPPO",
        storage_gb=256,
        colour="Stellar Purple",
        selling_price=price,
        availability=availability,
    )


def test_cheapest_in_stock_product_ranks_first():
    products = [
        make_product("Retailer A", 60000),
        make_product("Retailer B", 57998),
        make_product("Retailer C", 59000),
    ]

    ranked = ComparisonService.rank_products(products)

    assert ranked[1].comparison["rank"] == 1
    assert ranked[1].comparison["effective_price"] == 57998
    assert ranked[0].comparison["rank"] == 3


def test_in_stock_product_ranks_before_out_of_stock():
    products = [
        make_product("Retailer A", 50000, "out_of_stock"),
        make_product("Retailer B", 60000, "in_stock"),
    ]

    ranked = ComparisonService.rank_products(products)

    assert ranked[1].comparison["rank"] == 1
    assert ranked[0].comparison["rank"] == 2


def test_different_storage_variants_are_not_compared():
    products = [
        make_product("Retailer A", 50000),
        make_product("Retailer B", 60000),
    ]

    products[1].storage_gb = 512

    ranked = ComparisonService.rank_products(products)

    assert ranked[0].comparison["total_comparable_listings"] == 1
    assert ranked[1].comparison["total_comparable_listings"] == 1


def test_missing_price_is_handled():
    products = [
        make_product("Retailer A", None),
        make_product("Retailer B", 60000),
    ]

    ComparisonService.rank_products(products)

    assert products[1].comparison["rank"] == 1
    assert products[1].comparison["effective_price"] == 60000
    assert products[0].comparison["rank"] == 2
    assert products[0].comparison["effective_price"] is None
