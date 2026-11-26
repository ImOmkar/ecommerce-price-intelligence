
import logging

from app.services.search_service import SearchService


logger = logging.getLogger(__name__)


class BackgroundScrapingService:

    def __init__(
        self,
        scraper_registry,
        search_queries,
        emi_default_interest_rate=15,
        emi_default_tenures=(3, 6, 9, 12, 18, 24),
    ):
        self.scraper_registry = scraper_registry
        self.search_queries = search_queries
        self.emi_default_interest_rate = emi_default_interest_rate
        self.emi_default_tenures = emi_default_tenures

    def run_refresh(self):
        """
        Execute configured product searches and persist their results
        using the existing SearchService.
        """

        summary = {
            "queries_processed": 0,
            "total_products_found": 0,
            "successful_queries": 0,
            "failed_queries": 0,
            "runs": [],
        }

        for query in self.search_queries:

            logger.info(
                "Starting scheduled product refresh: %s",
                query
            )

            try:
                search_service = SearchService(
                    scraper_registry=self.scraper_registry,
                    emi_default_interest_rate=(
                        self.emi_default_interest_rate
                    ),
                    emi_default_tenures=self.emi_default_tenures,
                )

                result = search_service.search_products(
                    model=query
                )

                products_found = result["total_results"]

                persistence_summary = [
                    {
                        "retailer": item["retailer"],
                        "status": item["status"],
                        "products_found": item["products_found"],
                    }
                    for item in result.get("persistence", [])
                ]

                summary["queries_processed"] += 1
                summary["successful_queries"] += 1
                summary["total_products_found"] += products_found

                summary["runs"].append({
                    "query": query,
                    "status": "completed",
                    "products_found": products_found,
                    "retailer_errors": result.get(
                        "retailer_errors", []
                    ),
                    "persistence": persistence_summary,
                })

                logger.info(
                    "Scheduled refresh completed for '%s'. "
                    "Products found: %s",
                    query,
                    products_found,
                )

            except Exception as exc:
                summary["queries_processed"] += 1
                summary["failed_queries"] += 1

                logger.exception(
                    "Scheduled refresh failed for query: %s",
                    query
                )

                summary["runs"].append({
                    "query": query,
                    "status": "failed",
                    "error": str(exc),
                })

        logger.info(
            "Scheduled refresh finished. "
            "Queries: %s, Products: %s, Failed: %s",
            summary["queries_processed"],
            summary["total_products_found"],
            summary["failed_queries"],
        )

        return summary
