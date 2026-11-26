from datetime import datetime, timezone
from urllib.parse import urlsplit, urlunsplit
import logging

from app.extensions import db
from app.models import RetailerListing, PriceRecord, ScrapeRun, Offer, ProductVariant
from app.services.product_matching_service import ProductMatchingService


logger = logging.getLogger(__name__)


def utc_now():
    return datetime.now(timezone.utc)


class ProductPersistenceService:
    
    
    @staticmethod
    def _persist_offers(listing, scraped_product, scrape_run):
        """
        Persist verified offers for a retailer listing.

        Update an existing active offer when its identifying
        details match; otherwise create a new offer.
        """
        scraped_offers = getattr(scraped_product, "offers", []) or []

        persisted_count = 0

        for scraped_offer in scraped_offers:
            existing_offer = Offer.query.filter_by(
                listing_id=listing.id,
                offer_type=scraped_offer.offer_type,
                bank=scraped_offer.bank,
                offer_text=scraped_offer.offer_text,
                source_url=scraped_offer.source_url,
                is_active=True
            ).first()

            if existing_offer is None:
                existing_offer = Offer(
                    listing_id=listing.id,
                    offer_type=scraped_offer.offer_type,
                    bank=scraped_offer.bank,
                    offer_text=scraped_offer.offer_text,
                    source_url=scraped_offer.source_url
                )

                db.session.add(existing_offer)

            # Update offer details.
            existing_offer.scrape_run_id = scrape_run.id
            existing_offer.discount_amount = scraped_offer.discount_amount
            existing_offer.discount_percentage = (
                scraped_offer.discount_percentage
            )
            existing_offer.min_transaction_amount = (
                scraped_offer.min_transaction_amount
            )
            existing_offer.max_discount = scraped_offer.max_discount
            existing_offer.emi_available = scraped_offer.emi_available
            existing_offer.emi_tenure_months = (
                scraped_offer.emi_tenure_months
            )
            existing_offer.emi_interest_rate = (
                scraped_offer.emi_interest_rate
            )
            existing_offer.terms = scraped_offer.terms
            existing_offer.is_active = True
            existing_offer.scraped_at = (
                scraped_product.scraped_at or utc_now()
            )

            persisted_count += 1

        return persisted_count


    @staticmethod
    def _normalize_product_url(url):
        """
        Remove URL fragments and trailing path slashes.
        Preserve query parameters because they may identify a product.
        """
        parts = urlsplit(url.strip())

        path = parts.path.rstrip("/")

        return urlunsplit((
            parts.scheme.lower(),
            parts.netloc.lower(),
            path,
            parts.query,
            ""
        ))

    @staticmethod
    def _calculate_discount(mrp, selling_price):
        if mrp is None or selling_price is None or mrp <= 0:
            return None, None

        discount_amount = max(mrp - selling_price, 0)
        discount_percentage = (discount_amount / mrp) * 100

        return round(discount_amount, 2), round(discount_percentage, 2)

    @classmethod
    def _persist_product(cls, retailer, scraped_product, scrape_run):
        if not scraped_product.product_url:
            raise ValueError("Scraped product URL is required.")

        product_url = cls._normalize_product_url(
            scraped_product.product_url
        )

        # Match or create the canonical product and its variant.
        product, variant = ProductMatchingService.match_or_create(
            scraped_product
        )

        # A retailer listing is unique by retailer and normalized URL.
        listing = RetailerListing.query.filter_by(
            retailer_id=retailer.id,
            product_url=product_url
        ).first()

        if listing is None:
            listing = RetailerListing(
                variant_id=variant.id,
                retailer_id=retailer.id,
                retailer_product_id=scraped_product.retailer_product_id,
                product_url=product_url
            )
            db.session.add(listing)
        else:
            listing.variant_id = variant.id

            if scraped_product.retailer_product_id:
                listing.retailer_product_id = (
                    scraped_product.retailer_product_id
                )

        # Refresh listing metadata without overwriting existing values
        # with missing scraper data.
        if scraped_product.image_url:
            listing.image_url = scraped_product.image_url

        if scraped_product.seller:
            listing.seller = scraped_product.seller

        if scraped_product.rating is not None:
            listing.rating = scraped_product.rating

        if scraped_product.review_count is not None:
            listing.review_count = scraped_product.review_count

        listing.is_active = True
        listing.last_seen_at = scraped_product.scraped_at

        db.session.flush()

        discount_amount, discount_percentage = cls._calculate_discount(
            scraped_product.mrp,
            scraped_product.selling_price
        )

        # Always create a new record: unchanged prices are still
        # useful observations in the price history.
        price_record = PriceRecord(
            listing_id=listing.id,
            scrape_run_id=scrape_run.id,
            currency=scraped_product.currency or "INR",
            mrp=scraped_product.mrp,
            selling_price=scraped_product.selling_price,
            discount_amount=discount_amount,
            discount_percentage=discount_percentage,
            availability=scraped_product.availability or "unknown",
            scraped_at=scraped_product.scraped_at or utc_now()
        )

        db.session.add(price_record)

        # Persist verified bank offers, coupons and EMI offers.
        cls._persist_offers(
            listing,
            scraped_product,
            scrape_run
        )

        return listing, price_record

    @classmethod
    def persist_retailer_results(
        cls,
        retailer,
        search_query,
        scraped_products
    ):
        """
        Persist one retailer's search results.

        Each product is isolated with a nested transaction, so a
        single product failure does not discard other valid results.
        """
        scrape_run = ScrapeRun(
            retailer_id=retailer.id,
            search_query=search_query,
            status="running",
            started_at=utc_now()
        )

        db.session.add(scrape_run)
        db.session.flush()

        persisted_products = []
        persisted_count = 0
        errors = []

        try:
            for scraped_product in scraped_products:
                try:
                    with db.session.begin_nested():
                        listing, price_record = cls._persist_product(
                            retailer,
                            scraped_product,
                            scrape_run,
                        )

                        variant = db.session.get(
                            ProductVariant,
                            listing.variant_id,
                        )

                        if variant is None:
                            raise RuntimeError(
                                f"Product variant not found for listing {listing.id}"
                            )

                        db.session.flush()

                        persisted_products.append({
                            "product_url": listing.product_url,
                            "product_id": variant.product_id,
                            "variant_id": variant.id,
                            "listing_id": listing.id,
                            "price_record_id": price_record.id,
                        })

                    persisted_count += 1

                except Exception as exc:
                    errors.append({
                        "product": scraped_product.product_name,
                        "error": str(exc),
                    })

            scrape_run.products_found = persisted_count
            scrape_run.completed_at = utc_now()

            if errors and persisted_count:
                scrape_run.status = "partial"
            elif errors:
                scrape_run.status = "failed"
            else:
                scrape_run.status = "completed"

            if errors:
                scrape_run.error_message = (
                    f"{len(errors)} product(s) failed to persist."
                )

            db.session.commit()

            return {
                "scrape_run_id": scrape_run.id,
                "crawl_id": scrape_run.crawl_id,
                "retailer": retailer.name,
                "status": scrape_run.status,
                "products_found": persisted_count,
                "errors": errors,
                "persisted_products": persisted_products,
            }

        except Exception:
            db.session.rollback()
            logger.exception(
                "Failed to persist scrape run for retailer %s",
                retailer.name
            )
            raise
        
        
    @staticmethod
    def record_failed_run(retailer, search_query, error_message):
        """
        Record a retailer search that failed before products
        could be persisted.
        """
        now = utc_now()

        scrape_run = ScrapeRun(
            retailer_id=retailer.id,
            search_query=search_query,
            status="failed",
            products_found=0,
            error_message=str(error_message)[:1000],
            started_at=now,
            completed_at=now
        )

        try:
            db.session.add(scrape_run)
            db.session.commit()
            return scrape_run

        except Exception:
            db.session.rollback()
            logger.exception(
                "Could not record failed scrape run for %s",
                retailer.name
            )
            raise
