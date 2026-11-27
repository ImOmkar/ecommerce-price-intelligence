
# from datetime import datetime, timedelta, timezone

# from app.extensions import db
# from app.models import (
#     Product,
#     ProductVariant,
#     Retailer,
#     RetailerListing,
#     PriceRecord,
# )
# from app.services.search_service import SearchService


# def create_test_listing():
#     retailer = Retailer.query.filter_by(code="vijay_sales").first()

#     product = Product(
#         brand="OPPO",
#         model="find x10 pro max",
#         model_number="CPH0001",
#     )
#     db.session.add(product)
#     db.session.flush()

#     variant = ProductVariant(
#         product_id=product.id,
#         storage_gb=512,
#         colour="Titanium Grey",
#         variant_identifier="CPH0001",
#     )
#     db.session.add(variant)
#     db.session.flush()

#     listing = RetailerListing(
#         variant_id=variant.id,
#         retailer_id=retailer.id,
#         retailer_product_id="TEST-001",
#         product_url="https://www.vijaysales.com/test-product",
#         is_active=True,
#     )
#     db.session.add(listing)
#     db.session.flush()

#     old_time = datetime.now(timezone.utc) - timedelta(days=1)
#     latest_time = datetime.now(timezone.utc)

#     old_price = PriceRecord(
#         listing_id=listing.id,
#         currency="INR",
#         mrp=239999,
#         selling_price=219999,
#         availability="in_stock",
#         scraped_at=old_time,
#     )

#     latest_price = PriceRecord(
#         listing_id=listing.id,
#         currency="INR",
#         mrp=239999,
#         selling_price=199999,
#         availability="in_stock",
#         scraped_at=latest_time,
#     )

#     db.session.add_all([old_price, latest_price])
#     db.session.commit()

#     return listing, latest_price


# def test_search_api_reads_latest_database_price(app, monkeypatch):
#     listing, latest_price = create_test_listing()

#     def fail_if_live_scraping_is_called(*args, **kwargs):
#         raise AssertionError("Live scraping must not run during API search")

#     monkeypatch.setattr(
#         SearchService,
#         "search_products",
#         fail_if_live_scraping_is_called,
#     )

#     client = app.test_client()

#     response = client.post(
#         "/api/search",
#         json={
#             "model": "OPPO Find X10 Pro Max",
#             "storage_gb": 512,
#             "colour": "Titanium Grey",
#         },
#     )

#     assert response.status_code == 200

#     payload = response.get_json()

#     assert payload["success"] is True

#     data = payload["data"]
    
#     assert len(data["retailer_refresh_status"]) == 4

#     assert all(
#         "retailer" in item and "status" in item
#         for item in data["retailer_refresh_status"]
#     )

#     assert data["total_results"] == 1
#     assert len(data["results"]) == 1

#     result = data["results"][0]

#     assert result["brand"] == "OPPO"
#     assert result["storage_gb"] == 512
#     assert result["colour"] == "Titanium Grey"
#     assert result["selling_price"] == 199999
#     assert result["source"] == "Vijay Sales"
#     assert result["listing_id"] == listing.id
#     assert result["price_record_id"] == latest_price.id
#     assert isinstance(result["scraped_at"], str)

#     # Database-backed searches do not scrape or persist new records.
#     assert data["persistence"] == []
#     assert data["retailer_errors"] == []

#     assert PriceRecord.query.count() == 2


# def test_search_api_filters_by_budget(app):
#     create_test_listing()

#     client = app.test_client()

#     response = client.post(
#         "/api/search",
#         json={
#             "model": "OPPO Find X10 Pro Max",
#             "budget": 150000,
#         },
#     )

#     assert response.status_code == 200
#     assert response.get_json()["data"]["total_results"] == 0


# def test_search_api_returns_empty_results_for_unknown_product(app):
#     client = app.test_client()

#     response = client.post(
#         "/api/search",
#         json={
#             "model": "Unknown Smartphone Model",
#         },
#     )

#     assert response.status_code == 200

#     data = response.get_json()["data"]
    
#     assert len(data["retailer_refresh_status"]) == 4

#     assert data["total_results"] == 0
#     assert data["results"] == []





from datetime import datetime, timezone

from app.scrapers.schemas import ScrapedProduct
from app.services.search_service import SearchService


def test_search_api_returns_live_scraped_results(app, monkeypatch):
    scraped_at = datetime.now(timezone.utc)

    product = ScrapedProduct(
        product_name="OPPO Find X10 Pro Max 512GB Titanium Grey",
        product_url="https://www.vijaysales.com/test-product",
        source="Vijay Sales",
        brand="OPPO",
        model="Find X10 Pro Max",
        storage_gb=512,
        colour="Titanium Grey",
        selling_price=199999,
        mrp=239999,
        availability="in_stock",
        scraped_at=scraped_at,
        product_id=1,
        variant_id=1,
        listing_id=1,
        price_record_id=1,
    )

    captured = {}

    def mock_search(self, **kwargs):
        captured.update(kwargs)
        return {
            "query": kwargs,
            "total_results": 1,
            "results": [product],
            "retailer_errors": [],
            "persistence": [],
        }

    monkeypatch.setattr(SearchService, "search_products", mock_search)

    client = app.test_client()

    response = client.post(
        "/api/search",
        json={
            "model": "OPPO Find X10 Pro Max",
            "storage_gb": 512,
            "colour": "Titanium Grey",
        },
    )

    assert response.status_code == 200

    payload = response.get_json()
    assert payload["success"] is True

    data = payload["data"]
    assert data["total_results"] == 1
    assert len(data["results"]) == 1

    result = data["results"][0]

    assert result["brand"] == "OPPO"
    assert result["storage_gb"] == 512
    assert result["colour"] == "Titanium Grey"
    assert result["selling_price"] == 199999
    assert result["source"] == "Vijay Sales"
    assert result["listing_id"] == 1
    assert result["price_record_id"] == 1
    assert result["scraped_at"] == scraped_at.isoformat()

    assert captured["model"] == "OPPO Find X10 Pro Max"
    assert captured["storage_gb"] == 512
    assert captured["colour"] == "Titanium Grey"


def test_search_api_passes_budget_to_search_service(app, monkeypatch):
    captured = {}

    def mock_search(self, **kwargs):
        captured.update(kwargs)
        return {
            "query": kwargs,
            "total_results": 0,
            "results": [],
            "retailer_errors": [],
            "persistence": [],
        }

    monkeypatch.setattr(SearchService, "search_products", mock_search)

    client = app.test_client()

    response = client.post(
        "/api/search",
        json={
            "model": "OPPO Find X10 Pro Max",
            "budget": 150000,
        },
    )

    assert response.status_code == 200
    assert captured["budget"] == 150000


def test_search_api_returns_empty_results_for_unknown_product(app, monkeypatch):
    def mock_search(self, **kwargs):
        return {
            "query": kwargs,
            "total_results": 0,
            "results": [],
            "retailer_errors": [],
            "persistence": [],
        }

    monkeypatch.setattr(SearchService, "search_products", mock_search)

    client = app.test_client()

    response = client.post(
        "/api/search",
        json={
            "model": "Unknown Smartphone Model",
        },
    )

    assert response.status_code == 200

    data = response.get_json()["data"]

    assert data["total_results"] == 0
    assert data["results"] == []
