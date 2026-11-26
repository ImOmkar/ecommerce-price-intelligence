
from datetime import datetime, timedelta, timezone

from app.extensions import db
from app.models import (
    Product,
    ProductVariant,
    Retailer,
    RetailerListing,
    PriceRecord,
)


def create_price_history_data():
    retailer = Retailer.query.filter_by(
        code="vijay_sales"
    ).first()

    product = Product(
        brand="OPPO",
        model="find x10 pro max",
        model_number="CPH0001",
    )
    db.session.add(product)
    db.session.flush()

    variant = ProductVariant(
        product_id=product.id,
        storage_gb=512,
        colour="Titanium Grey",
        variant_identifier="CPH0001",
    )
    db.session.add(variant)
    db.session.flush()

    listing = RetailerListing(
        variant_id=variant.id,
        retailer_id=retailer.id,
        retailer_product_id="TEST-001",
        product_url="https://www.vijaysales.com/test-product",
        is_active=True,
    )
    db.session.add(listing)
    db.session.flush()

    old_time = datetime.now(timezone.utc) - timedelta(days=1)
    latest_time = datetime.now(timezone.utc)

    records = [
        PriceRecord(
            listing_id=listing.id,
            currency="INR",
            mrp=239999,
            selling_price=219999,
            availability="in_stock",
            scraped_at=old_time,
        ),
        PriceRecord(
            listing_id=listing.id,
            currency="INR",
            mrp=239999,
            selling_price=199999,
            availability="in_stock",
            scraped_at=latest_time,
        ),
    ]

    db.session.add_all(records)
    db.session.commit()

    return product, listing, records


def test_price_history_returns_chronological_records(app):
    product, listing, records = create_price_history_data()

    client = app.test_client()

    response = client.get(
        f"/api/price-history/{product.id}"
    )

    assert response.status_code == 200

    payload = response.get_json()

    assert payload["success"] is True

    data = payload["data"]

    assert data["product"]["id"] == product.id
    assert data["total_records"] == 2

    retailer = data["retailers"][0]
    history_listing = retailer["listings"][0]

    assert retailer["retailer"] == "Vijay Sales"
    assert history_listing["listing_id"] == listing.id

    history = history_listing["price_history"]

    assert len(history) == 2
    assert history[0]["selling_price"] == 219999
    assert history[1]["selling_price"] == 199999

    assert history[0]["scraped_at"] < history[1]["scraped_at"]


def test_price_history_returns_variant_and_scrape_metadata(app):
    product, _, _ = create_price_history_data()

    client = app.test_client()

    response = client.get(
        f"/api/price-history/{product.id}"
    )

    assert response.status_code == 200

    data = response.get_json()["data"]

    listing = data["retailers"][0]["listings"][0]

    assert listing["variant"]["storage_gb"] == 512
    assert listing["variant"]["colour"] == "Titanium Grey"

    record = listing["price_history"][0]

    assert record["currency"] == "INR"
    assert record["mrp"] == 239999
    assert record["availability"] == "in_stock"
    assert record["scraped_at"] is not None


def test_price_history_returns_404_for_unknown_product(app):
    client = app.test_client()

    response = client.get("/api/price-history/999999")

    assert response.status_code == 404

    payload = response.get_json()

    assert payload["success"] is False
    assert payload["message"] == "Product not found"
