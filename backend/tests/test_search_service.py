from app.models import (
    Retailer,
    RetailerListing,
    PriceRecord,
    ScrapeRun,
)
from app.scrapers.schemas import ScrapedProduct
from app.services.search_service import SearchService


def make_product(url, price):
    return ScrapedProduct(
        product_name="OPPO Find X10 Pro Max 512GB Titanium Grey",
        product_url=url,
        source="Test Retailer",
        brand="OPPO",
        storage_gb=512,
        colour="Titanium Grey",
        mrp=239999,
        selling_price=price,
        availability="unknown"
    )


class CromaTestScraper:
    def __init__(self, retailer):
        self.retailer = retailer

    def search(self, model, storage_gb=None, colour=None):
        return [
            make_product(
                "https://croma.example.com/oppo-find-x10",
                199999
            )
        ]


class VijaySalesFailingScraper:
    def __init__(self, retailer):
        self.retailer = retailer

    def search(self, model, storage_gb=None, colour=None):
        raise RuntimeError("Simulated retailer failure")


class RelianceTestScraper:
    def __init__(self, retailer):
        self.retailer = retailer

    def search(self, model, storage_gb=None, colour=None):
        return [
            make_product(
                "https://reliance.example.com/oppo-find-x10",
                189999
            )
        ]


class PoorvikaTestScraper:
    def __init__(self, retailer):
        self.retailer = retailer

    def search(self, model, storage_gb=None, colour=None):
        return []


def test_search_persists_successful_retailers_when_one_fails(app):
    registry = {
        "croma": CromaTestScraper,
        "vijay_sales": VijaySalesFailingScraper,
        "reliance_digital": RelianceTestScraper,
        "poorvika": PoorvikaTestScraper,
    }

    service = SearchService(registry)

    result = service.search_products(
        model="OPPO Find X10 Pro Max",
        storage_gb=512,
        colour="Titanium Grey"
    )
    
    print("\nSEARCH RESULT:", result)

    # Both successful retailers return products.
    assert result["total_results"] == 2
    assert len(result["results"]) == 2

    # Both successful retailers persist their listings and prices.
    assert RetailerListing.query.count() == 2
    assert PriceRecord.query.count() == 2

    # Each attempted retailer gets a scrape run.
    assert ScrapeRun.query.count() == 4

    runs = {
        run.retailer.code: run.status
        for run in ScrapeRun.query.all()
    }

    assert runs["croma"] == "completed"
    assert runs["vijay_sales"] == "failed"
    assert runs["reliance_digital"] == "completed"
    assert runs["poorvika"] == "completed"

    # One retailer failure does not prevent other results.
    assert len(result["retailer_errors"]) == 1
    assert result["retailer_errors"][0]["retailer"] == "Vijay Sales"

    assert len(result["persistence"]) == 3
    
    poorvika_run = next(
        item for item in result["persistence"]
        if item["retailer"] == "Poorvika"
    )

    assert poorvika_run["status"] == "completed"
    assert poorvika_run["products_found"] == 0
