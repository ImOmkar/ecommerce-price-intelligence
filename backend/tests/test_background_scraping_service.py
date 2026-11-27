
from unittest.mock import MagicMock

from app.services.background_scraping_service import (
    BackgroundScrapingService,
)


def test_background_refresh_processes_multiple_queries(monkeypatch):
    search_service = MagicMock()

    search_service.search_products.side_effect = [
        {
            "total_results": 2,
            "retailer_errors": [],
            "persistence": [
                {
                    "retailer": "Reliance Digital",
                    "status": "completed",
                    "products_found": 2,
                }
            ],
        },
        {
            "total_results": 3,
            "retailer_errors": [],
            "persistence": [
                {
                    "retailer": "Vijay Sales",
                    "status": "completed",
                    "products_found": 3,
                }
            ],
        },
    ]

    monkeypatch.setattr(
        "app.services.background_scraping_service.SearchService",
        lambda **kwargs: search_service,
    )

    service = BackgroundScrapingService(
        scraper_registry={},
        search_queries=["OPPO Reno16c", "Vivo T5x"],
    )

    summary = service.run_refresh()

    assert summary["queries_processed"] == 2
    assert summary["successful_queries"] == 2
    assert summary["failed_queries"] == 0
    assert summary["total_products_found"] == 5
    assert summary["partial_queries"] == 0

    assert len(summary["runs"]) == 2

    assert search_service.search_products.call_count == 2


def test_background_refresh_continues_after_query_failure(monkeypatch):
    search_service = MagicMock()

    search_service.search_products.side_effect = [
        RuntimeError("Simulated scraping failure"),
        {
            "total_results": 2,
            "retailer_errors": [],
            "persistence": [],
        },
    ]

    monkeypatch.setattr(
        "app.services.background_scraping_service.SearchService",
        lambda **kwargs: search_service,
    )

    service = BackgroundScrapingService(
        scraper_registry={},
        search_queries=["OPPO Reno16c", "Vivo T5x"],
    )

    summary = service.run_refresh()

    assert summary["queries_processed"] == 2
    assert summary["successful_queries"] == 1
    assert summary["failed_queries"] == 1
    assert summary["total_products_found"] == 2
    assert summary["partial_queries"] == 0
    assert summary["runs"][0]["status"] == "failed"
    assert summary["runs"][1]["status"] == "completed"

    assert search_service.search_products.call_count == 2


def test_background_refresh_handles_empty_queries():
    service = BackgroundScrapingService(
        scraper_registry={},
        search_queries=[],
    )

    summary = service.run_refresh()

    assert summary["queries_processed"] == 0
    assert summary["successful_queries"] == 0
    assert summary["failed_queries"] == 0
    assert summary["total_products_found"] == 0
    assert summary["runs"] == []
    assert summary["partial_queries"] == 0
    
    
    
def test_background_refresh_reports_partial_retailer_failure(monkeypatch):
    search_service = MagicMock()

    search_service.search_products.return_value = {
        "total_results": 2,
        "retailer_errors": [
            {"retailer": "Poorvika", "error": "Retailer search failed"}
        ],
        "persistence": [
            {
                "retailer": "Vijay Sales",
                "status": "completed",
                "products_found": 2,
            }
        ],
    }

    monkeypatch.setattr(
        "app.services.background_scraping_service.SearchService",
        lambda **kwargs: search_service,
    )

    service = BackgroundScrapingService(
        scraper_registry={},
        search_queries=["Vivo T5x"],
    )

    summary = service.run_refresh()

    assert summary["successful_queries"] == 0
    assert summary["partial_queries"] == 1
    assert summary["failed_queries"] == 0
    assert summary["runs"][0]["status"] == "partial"


def test_background_refresh_reports_total_retailer_failure(monkeypatch):
    search_service = MagicMock()

    search_service.search_products.return_value = {
        "total_results": 0,
        "retailer_errors": [
            {"retailer": "Poorvika", "error": "Search failed"},
            {"retailer": "Vijay Sales", "error": "Search failed"},
        ],
        "persistence": [],
    }

    monkeypatch.setattr(
        "app.services.background_scraping_service.SearchService",
        lambda **kwargs: search_service,
    )

    service = BackgroundScrapingService(
        scraper_registry={},
        search_queries=["Vivo T5x"],
    )

    summary = service.run_refresh()

    assert summary["successful_queries"] == 0
    assert summary["partial_queries"] == 0
    assert summary["failed_queries"] == 1
    assert summary["runs"][0]["status"] == "failed"


def test_background_refresh_reports_partial_persistence(monkeypatch):
    search_service = MagicMock()

    search_service.search_products.return_value = {
        "total_results": 2,
        "retailer_errors": [
            {"retailer": "Poorvika", "error": "Some products could not be persisted"}
        ],
        "persistence": [
            {
                "retailer": "Poorvika",
                "status": "partial",
                "products_found": 2,
            }
        ],
    }

    monkeypatch.setattr(
        "app.services.background_scraping_service.SearchService",
        lambda **kwargs: search_service,
    )

    service = BackgroundScrapingService(
        scraper_registry={},
        search_queries=["Vivo T5x"],
    )

    summary = service.run_refresh()

    assert summary["successful_queries"] == 0
    assert summary["partial_queries"] == 1
    assert summary["failed_queries"] == 0
    assert summary["runs"][0]["status"] == "partial"
