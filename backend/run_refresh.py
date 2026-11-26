
import logging
import json

from app import create_app
from app.scrapers.registry import SCRAPER_REGISTRY
from app.services.background_scraping_service import (
    BackgroundScrapingService,
)


logging.basicConfig(
    level=logging.INFO,
    format=(
        "%(asctime)s | %(levelname)s | "
        "%(name)s | %(message)s"
    ),
)


def main():
    app = create_app()

    with app.app_context():
        service = BackgroundScrapingService(
            scraper_registry=SCRAPER_REGISTRY,
            search_queries=app.config["SCRAPE_SEARCH_QUERIES"],
            emi_default_interest_rate=(
                app.config["EMI_DEFAULT_ANNUAL_INTEREST_RATE"]
            ),
            emi_default_tenures=(
                app.config["EMI_DEFAULT_TENURES"]
            ),
        )

        summary = service.run_refresh()

        print("\n========== REFRESH SUMMARY ==========")
        print(json.dumps(summary, indent=4, default=str))


if __name__ == "__main__":
    main()
