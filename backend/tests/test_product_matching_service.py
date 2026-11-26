
from app.extensions import db
from app.models import Product, ProductVariant
from app.scrapers.schemas import ScrapedProduct
from app.services.product_matching_service import ProductMatchingService


def make_product(
    name,
    storage=512,
    colour="Titanium Grey",
    model_number=None,
):
    return ScrapedProduct(
        product_name=name,
        product_url="https://example.com/product",
        source="Test Retailer",
        brand="OPPO",
        storage_gb=storage,
        colour=colour,
        model_number=model_number,
    )


def test_same_model_and_variant_are_reused(app):
    first = make_product(
        "OPPO Find X10 Pro Max 5G (12GB RAM, 512GB Storage)"
    )

    second = make_product(
        "OPPO Find X10 Pro Max 512GB 5G Smartphone"
    )

    product_one, variant_one = (
        ProductMatchingService.match_or_create(first)
    )

    product_two, variant_two = (
        ProductMatchingService.match_or_create(second)
    )

    assert product_one.id == product_two.id
    assert variant_one.id == variant_two.id

    assert Product.query.count() == 1
    assert ProductVariant.query.count() == 1


def test_different_storage_creates_separate_variants(app):
    first = make_product(
        "OPPO Find X10 Pro Max 256GB 5G",
        storage=256,
    )

    second = make_product(
        "OPPO Find X10 Pro Max 512GB 5G",
        storage=512,
    )

    product_one, variant_one = (
        ProductMatchingService.match_or_create(first)
    )

    product_two, variant_two = (
        ProductMatchingService.match_or_create(second)
    )

    assert product_one.id == product_two.id
    assert variant_one.id != variant_two.id

    assert Product.query.count() == 1
    assert ProductVariant.query.count() == 2


def test_different_colours_create_separate_variants(app):
    first = make_product(
        "OPPO Find X10 Pro Max 512GB Titanium Grey",
        colour="Titanium Grey",
    )

    second = make_product(
        "OPPO Find X10 Pro Max 512GB Black",
        colour="Black",
    )

    product_one, variant_one = (
        ProductMatchingService.match_or_create(first)
    )

    product_two, variant_two = (
        ProductMatchingService.match_or_create(second)
    )

    assert product_one.id == product_two.id
    assert variant_one.id != variant_two.id

    assert ProductVariant.query.count() == 2


def test_unknown_variant_attributes_are_not_assumed_equal(app):
    first = make_product(
        "OPPO Find X10 Pro Max 5G",
        storage=None,
        colour=None,
    )

    second = make_product(
        "OPPO Find X10 Pro Max Smartphone",
        storage=None,
        colour=None,
    )

    product_one, variant_one = (
        ProductMatchingService.match_or_create(first)
    )

    product_two, variant_two = (
        ProductMatchingService.match_or_create(second)
    )

    assert product_one.id == product_two.id
    assert variant_one.id != variant_two.id
