
import logging
from zoneinfo import ZoneInfo

from apscheduler.schedulers.blocking import BlockingScheduler

from app.scrapers.registry import SCRAPER_REGISTRY
from app.services.background_scraping_service import (
    BackgroundScrapingService,
)


logger = logging.getLogger(__name__)


def run_scheduled_refresh(app):
    """Execute a refresh inside the Flask application context."""

    with app.app_context():
        logger.info("Starting scheduled scraping job")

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

        logger.info(
            "Scheduled scraping job completed: %s",
            summary,
        )

        return summary


def create_scheduler(app):
    """Configure the scheduled retailer refresh."""

    scheduler = BlockingScheduler(
        timezone=ZoneInfo(app.config["SCHEDULER_TIMEZONE"])
    )

    scheduler.add_job(
        func=run_scheduled_refresh,
        trigger="interval",
        hours=app.config["SCRAPE_REFRESH_INTERVAL_HOURS"],
        args=[app],
        id="retailer_product_refresh",
        name="Retailer Product Refresh",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
        misfire_grace_time=3600,
    )

    return scheduler
