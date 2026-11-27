import asyncio
import logging
from decimal import Decimal, InvalidOperation
from app.repositories.retailer_repository import RetailerRepository
from app.services.product_persistence_service import (
    ProductPersistenceService,
)
from app.services.comparison_service import ComparisonService
from app.services.emi_calculator import EMICalculator

logger = logging.getLogger(__name__)


class SearchService:

    def __init__(
        self,
        scraper_registry,
        emi_default_interest_rate=15,
        emi_default_tenures=(3, 6, 9, 12, 18, 24),
    ):
        self.scraper_registry = scraper_registry
        self.emi_default_interest_rate = emi_default_interest_rate
        self.emi_default_tenures = emi_default_tenures
        
    @staticmethod
    def _filter_by_budget(products, budget):
        if budget is None:
            return products

        budget = Decimal(str(budget))

        filtered_products = []

        for product in products:
            if product.selling_price is None:
                continue

            try:
                selling_price = Decimal(str(product.selling_price))
            except (InvalidOperation, TypeError, ValueError):
                continue

            if selling_price <= budget:
                filtered_products.append(product)

        return filtered_products

    def _build_emi_comparison(self, product, down_payment=0):
        actual_offers = []

        for offer in product.offers or []:
            if not offer.emi_available:
                continue

            actual_calculation = None

            if (
                offer.emi_tenure_months is not None
                and offer.emi_interest_rate is not None
                and product.selling_price is not None
                and product.selling_price > 0
            ):
                actual_calculation = EMICalculator.calculate(
                    principal=product.selling_price,
                    annual_interest_rate=offer.emi_interest_rate,
                    tenure_months=offer.emi_tenure_months,
                )

            actual_offers.append({
                "offer_type": offer.offer_type,
                "bank": offer.bank,
                "offer_text": offer.offer_text,
                "interest_rate": offer.emi_interest_rate,
                "tenure_months": offer.emi_tenure_months,
                "source_url": offer.source_url,
                "calculation": actual_calculation,
            })

        actual_available = (
            product.emi_available
            or bool(actual_offers)
        )

        estimated_options = []
        financed_principal = None

        if product.selling_price is not None and product.selling_price > 0:
            financed_principal = (
                Decimal(str(product.selling_price))
                - Decimal(str(down_payment or 0))
            )

            if financed_principal > 0:
                estimated_options = EMICalculator.calculate_options(
                    principal=financed_principal,
                    annual_interest_rate=self.emi_default_interest_rate,
                    tenure_options=self.emi_default_tenures,
                )

        return {
            "actual": {
                "available": actual_available,
                "details_available": any(
                    item["calculation"] is not None
                    for item in actual_offers
                ),
                "offers": actual_offers,
            },
            "estimated": {
                "available": bool(estimated_options),
                "is_estimate": True,
                "assumption": {
                    "annual_interest_rate": self.emi_default_interest_rate,
                    "tenures_months": list(self.emi_default_tenures),
                    "down_payment": float(down_payment or 0),
                    "financed_principal": (
                        float(financed_principal)
                        if financed_principal is not None
                        else None
                    ),
                },
                "options": estimated_options,
            },
        }
        
        
    async def _scrape_one(self, scraper, model, storage_gb, colour):
        try:
            products = await asyncio.to_thread(
                scraper.search,
                model=model,
                storage_gb=storage_gb,
                colour=colour,
            )
            return list(products or []), None

        except Exception as exc:
            return [], exc

    async def _scrape_all(self, jobs, model, storage_gb, colour):
        tasks = [
            self._scrape_one(scraper, model, storage_gb, colour)
            for _, scraper in jobs
        ]

        return await asyncio.gather(*tasks)

    def search_products(self, model, storage_gb=None, colour=None, budget=None, down_payment=None):
        results = []
        errors = []
        persistence_results = []
        retailer_status = []

        retailers = RetailerRepository.get_all_active()

        # for retailer in retailers:
        #     scraper_class = self.scraper_registry.get(retailer.code)

        #     if scraper_class is None:
        #         errors.append({
        #             "retailer": retailer.name,
        #             "error": "Scraper not configured"
        #         })
                
        #         retailer_status.append({
        #             "retailer": retailer.name,
        #             "status": "failed",
        #             "products_found": 0,
        #             "message": "Scraper not configured"
        #         })
                
        #         continue

        #     try:
        #         scraper = scraper_class(retailer)

        #         products = scraper.search(
        #             model=model,
        #             storage_gb=storage_gb,
        #             colour=colour
        #         )

        #         products = list(products or [])
                
        #         retailer_status.append({
        #             "retailer": retailer.name,
        #             "status": "success" if products else "no_products_found",
        #             "products_found": len(products),
        #             "message": (
        #                 f"{len(products)} products found"
        #                 if products
        #                 else "Search completed, but no matching products were found"
        #             )
        #         })

        #     except Exception:
        #         logger.exception(
        #             "Search failed for retailer: %s",
        #             retailer.name
        #         )

        #         try:
        #             ProductPersistenceService.record_failed_run(
        #                 retailer=retailer,
        #                 search_query=model,
        #                 error_message="Retailer scraping failed"
        #             )
        #         except Exception:
        #             logger.exception(
        #                 "Could not record failed scrape run: %s",
        #                 retailer.name
        #             )

        #         errors.append({
        #             "retailer": retailer.name,
        #             "error": "Retailer search failed"
        #         })
                
        #         retailer_status.append({
        #             "retailer": retailer.name,
        #             "status": "failed",
        #             "products_found": 0,
        #             "message": "Retailer scraping failed"
        #         })

        #         continue
        
        
        jobs = []

        # Prepare configured scrapers.
        for retailer in retailers:
            scraper_class = self.scraper_registry.get(retailer.code)

            if scraper_class is None:
                errors.append({
                    "retailer": retailer.name,
                    "error": "Scraper not configured"
                })

                retailer_status.append({
                    "retailer": retailer.name,
                    "status": "failed",
                    "products_found": 0,
                    "message": "Scraper not configured"
                })
                continue

            try:
                jobs.append((retailer, scraper_class(retailer)))
            except Exception:
                logger.exception(
                    "Could not initialize scraper: %s",
                    retailer.name
                )

                errors.append({
                    "retailer": retailer.name,
                    "error": "Scraper initialization failed"
                })

                retailer_status.append({
                    "retailer": retailer.name,
                    "status": "failed",
                    "products_found": 0,
                    "message": "Scraper initialization failed"
                })

        # Execute all retailer scrapers concurrently.
        scrape_outputs = asyncio.run(
            self._scrape_all(jobs, model, storage_gb, colour)
        )

        # Process results and persist them on the main thread.
        for (retailer, scraper), (products, scrape_error) in zip(
            jobs, scrape_outputs
        ):
            if scrape_error is not None:
                logger.error(
                    "Search failed for retailer %s: %s",
                    retailer.name,
                    scrape_error
                )

                try:
                    ProductPersistenceService.record_failed_run(
                        retailer=retailer,
                        search_query=model,
                        error_message="Retailer scraping failed"
                    )
                except Exception:
                    logger.exception(
                        "Could not record failed scrape run: %s",
                        retailer.name
                    )

                errors.append({
                    "retailer": retailer.name,
                    "error": "Retailer search failed"
                })

                retailer_status.append({
                    "retailer": retailer.name,
                    "status": "failed",
                    "products_found": 0,
                    "message": "Retailer scraping failed"
                })
                continue

            retailer_status.append({
                "retailer": retailer.name,
                "status": "success" if products else "no_products_found",
                "products_found": len(products),
                "message": (
                    f"{len(products)} products found"
                    if products
                    else "Search completed, but no matching products were found"
                )
            })

            # Add actual and estimated EMI comparison to each result.
            
            
            for product in products:
                try:
                    product.emi_comparison = (
                        self._build_emi_comparison(product, down_payment=down_payment)
                    )
                except (ValueError, TypeError, ArithmeticError):
                    logger.exception(
                        "EMI calculation failed for product: %s",
                        product.product_name
                    )
                    product.emi_comparison = {
                        "actual": {
                            "available": product.emi_available,
                            "details_available": False,
                            "offers": [],
                        },
                        "estimated": {
                            "available": False,
                            "is_estimate": True,
                            "assumption": {
                                "annual_interest_rate": (
                                    self.emi_default_interest_rate
                                ),
                                "tenures_months": list(
                                    self.emi_default_tenures
                                ),
                            },
                            "options": [],
                        },
                    }

            results.extend(products)

            try:
                persistence_result = (
                    ProductPersistenceService.persist_retailer_results(
                        retailer=retailer,
                        search_query=model,
                        scraped_products=products
                    )
                )

                
                persistence_results.append(persistence_result)

                # Map persisted database IDs back to their scraped products.
                persisted_by_url = {
                    ProductPersistenceService._normalize_product_url(item["product_url"]): item
                    for item in persistence_result.get("persisted_products", [])
                }

                for product in products:
                    if not product.product_url:
                        continue

                    normalized_url = (
                        ProductPersistenceService._normalize_product_url(
                            product.product_url
                        )
                    )

                    persisted = persisted_by_url.get(normalized_url)

                    if persisted is None:
                        continue

                    product.product_id = persisted["product_id"]
                    product.variant_id = persisted["variant_id"]
                    product.listing_id = persisted["listing_id"]
                    product.price_record_id = persisted["price_record_id"]

                if persistence_result["status"] in ("partial", "failed"):

                    errors.append({
                        "retailer": retailer.name,
                        "error": "Some products could not be persisted",
                        "persisted": persistence_result["products_found"],
                        "failed": len(persistence_result["errors"])
                    })

            except Exception:
                logger.exception(
                    "Persistence failed for retailer: %s",
                    retailer.name
                )

                errors.append({
                    "retailer": retailer.name,
                    "error": "Scraped results could not be saved"
                })
                
        # Apply the optional budget filter to API results.
        results = self._filter_by_budget(results, budget)

        # Rank equivalent product variants across filtered results.
        results = ComparisonService.rank_products(results)

        return {
            "query": {
                "model": model,
                "storage_gb": storage_gb,
                "colour": colour,
                "budget": budget,
                "down_payment": down_payment,
            },
            "total_results": len(results),
            "results": results,
            "retailer_errors": errors,
            "persistence": persistence_results,
            "retailer_status": retailer_status,
        }
