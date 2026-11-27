
import logging
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation

from sqlalchemy import or_

from app.extensions import db
from app.models import (
    Product,
    ProductVariant,
    RetailerListing,
    Retailer,
    PriceRecord,
    ScrapeRun,
    Offer,
)
from app.scrapers.schemas import ScrapedProduct, ScrapedOffer
from app.services.comparison_service import ComparisonService
from app.services.emi_calculator import EMICalculator
from app.services.product_normalizer import ProductNormalizer


logger = logging.getLogger(__name__)


class DatabaseSearchService:

    def __init__(
        self,
        emi_default_interest_rate=15,
        emi_default_tenures=(3, 6, 9, 12, 18, 24),
    ):
        self.emi_default_interest_rate = emi_default_interest_rate
        self.emi_default_tenures = emi_default_tenures

    @staticmethod
    def _to_float(value):
        return float(value) if value is not None else None

    @staticmethod
    def _filter_by_budget(products, budget):
        if budget is None:
            return products

        budget = Decimal(str(budget))
        filtered = []

        for product in products:
            if product.selling_price is None:
                continue

            try:
                price = Decimal(str(product.selling_price))
            except (InvalidOperation, TypeError, ValueError):
                continue

            if price <= budget:
                filtered.append(product)

        return filtered

    def _build_emi_comparison(self, product, down_payment=0):
        actual_offers = []

        for offer in product.offers or []:
            if not offer.emi_available:
                continue

            calculation = None

            if (
                offer.emi_tenure_months is not None
                and offer.emi_interest_rate is not None
                and product.selling_price is not None
                and product.selling_price > 0
            ):
                calculation = EMICalculator.calculate(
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
                "calculation": calculation,
            })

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
                "available": product.emi_available or bool(actual_offers),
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

    @staticmethod
    def _get_matching_model_keys(model):
        brands = [
            row[0]
            for row in db.session.query(Product.brand).distinct().all()
            if row[0]
        ]

        return {
            ProductNormalizer.normalize_model_key(
                model,
                brand=brand,
            )
            for brand in brands
        } - {""}

    @staticmethod
    def _get_latest_price_subquery():
        return (
            db.session.query(PriceRecord.id)
            .filter(
                PriceRecord.listing_id == RetailerListing.id
            )
            .order_by(
                PriceRecord.scraped_at.desc(),
                PriceRecord.id.desc(),
            )
            .limit(1)
            .correlate(RetailerListing)
            .scalar_subquery()
        )

    @staticmethod
    def _load_active_offers(listing_ids):
        if not listing_ids:
            return {}

        now = datetime.now(timezone.utc)

        offers = Offer.query.filter(
            Offer.listing_id.in_(listing_ids),
            Offer.is_active.is_(True),
            or_(
                Offer.valid_from.is_(None),
                Offer.valid_from <= now,
            ),
            or_(
                Offer.valid_until.is_(None),
                Offer.valid_until >= now,
            ),
        ).order_by(
            Offer.scraped_at.desc(),
            Offer.id.desc(),
        ).all()

        offers_by_listing = {}

        for offer in offers:
            offers_by_listing.setdefault(
                offer.listing_id, []
            ).append(
                ScrapedOffer(
                    offer_type=offer.offer_type,
                    offer_text=offer.offer_text,
                    bank=offer.bank,
                    discount_amount=DatabaseSearchService._to_float(
                        offer.discount_amount
                    ),
                    discount_percentage=DatabaseSearchService._to_float(
                        offer.discount_percentage
                    ),
                    min_transaction_amount=DatabaseSearchService._to_float(
                        offer.min_transaction_amount
                    ),
                    max_discount=DatabaseSearchService._to_float(
                        offer.max_discount
                    ),
                    emi_available=bool(offer.emi_available),
                    emi_tenure_months=offer.emi_tenure_months,
                    emi_interest_rate=DatabaseSearchService._to_float(
                        offer.emi_interest_rate
                    ),
                    terms=offer.terms,
                    source_url=offer.source_url,
                )
            )

        return offers_by_listing

    def search_products(
        self,
        model,
        storage_gb=None,
        colour=None,
        budget=None,
        down_payment=None,):
        model = (model or "").strip()
        retailer_refresh_status = (
            self._get_retailer_refresh_status()
        )

        if not model:
            return {
                "query": {
                    "model": model,
                    "storage_gb": storage_gb,
                    "colour": colour,
                    "budget": budget,
                },
                "total_results": 0,
                "results": [],
                "retailer_errors": [],
                "persistence": [],
                "retailer_refresh_status": retailer_refresh_status,
            }

        model_keys = self._get_matching_model_keys(model)

        if not model_keys:
            matching_products = []
        else:
            matching_products = Product.query.filter(
                Product.model.in_(model_keys)
            ).all()

        if not matching_products:
            return {
                "query": {
                    "model": model,
                    "storage_gb": storage_gb,
                    "colour": colour,
                    "budget": budget,
                },
                "total_results": 0,
                "results": [],
                "retailer_errors": [],
                "persistence": [],
                "retailer_refresh_status": retailer_refresh_status,
            }

        product_ids = [product.id for product in matching_products]

        latest_price_id = self._get_latest_price_subquery()

        rows = (
            db.session.query(
                Product,
                ProductVariant,
                RetailerListing,
                Retailer,
                PriceRecord,
            )
            .join(
                ProductVariant,
                ProductVariant.product_id == Product.id,
            )
            .join(
                RetailerListing,
                RetailerListing.variant_id == ProductVariant.id,
            )
            .join(
                Retailer,
                Retailer.id == RetailerListing.retailer_id,
            )
            .join(
                PriceRecord,
                PriceRecord.id == latest_price_id,
            )
            .filter(
                Product.id.in_(product_ids),
                RetailerListing.is_active.is_(True),
                Retailer.is_active.is_(True),
            )
        )

        if storage_gb is not None:
            rows = rows.filter(
                ProductVariant.storage_gb == storage_gb
            )

        rows = rows.order_by(
            RetailerListing.id.asc()
        ).all()

        # Apply normalized colour matching in Python so punctuation
        # and spacing differences do not cause false mismatches.
        if colour:
            requested_colour = ProductNormalizer.normalize_colour(colour)

            rows = [
                row for row in rows
                if ProductNormalizer.normalize_colour(
                    row[1].colour
                ) == requested_colour
            ]

        listing_ids = [row[2].id for row in rows]
        offers_by_listing = self._load_active_offers(listing_ids)

        results = []

        for product, variant, listing, retailer, price_record in rows:
            product_name = f"{product.brand} {product.model}"

            if variant.storage_gb is not None:
                product_name += f" {variant.storage_gb}GB"

            if variant.colour:
                product_name += f" {variant.colour}"

            offers = offers_by_listing.get(listing.id, [])

            scraped_product = ScrapedProduct(
                product_name=product_name,
                product_url=listing.product_url,
                source=retailer.name,
                retailer_product_id=listing.retailer_product_id,
                brand=product.brand,
                model=product.model,
                storage_gb=variant.storage_gb,
                colour=variant.colour,
                model_number=variant.variant_identifier or product.model_number,
                image_url=listing.image_url,
                seller=listing.seller,
                currency=price_record.currency or "INR",
                mrp=self._to_float(price_record.mrp),
                selling_price=self._to_float(
                    price_record.selling_price
                ),
                emi_available=any(
                    offer.emi_available for offer in offers
                ),
                offers=offers,
                availability=price_record.availability or "unknown",
                rating=self._to_float(listing.rating),
                review_count=listing.review_count,
                scraped_at=price_record.scraped_at,
                product_id=product.id,
                variant_id=variant.id,
                listing_id=listing.id,
                price_record_id=price_record.id,
            )

            try:
                scraped_product.emi_comparison = (
                    self._build_emi_comparison(
                        scraped_product,
                        down_payment=down_payment or 0,
                    )
                )
            except (ValueError, TypeError, ArithmeticError):
                logger.exception(
                    "EMI calculation failed for listing %s",
                    listing.id,
                )

            results.append(scraped_product)

        results = self._filter_by_budget(results, budget)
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
            "retailer_errors": [],
            "persistence": [],
            "retailer_refresh_status": retailer_refresh_status,
        }
        
        
        
    @staticmethod
    def _get_retailer_refresh_status():
        retailers = Retailer.query.filter_by(
            is_active=True
        ).order_by(Retailer.name.asc()).all()

        refresh_status = []

        for retailer in retailers:
            latest_run = ScrapeRun.query.filter_by(
                retailer_id=retailer.id
            ).order_by(
                ScrapeRun.started_at.desc(),
                ScrapeRun.id.desc(),
            ).first()

            refresh_status.append({
                "retailer": retailer.name,
                "status": (
                    latest_run.status
                    if latest_run else "not_started"
                ),
                "products_found": (
                    latest_run.products_found
                    if latest_run else 0
                ),
                "started_at": (
                    latest_run.started_at.isoformat()
                    if latest_run and latest_run.started_at
                    else None
                ),
                "completed_at": (
                    latest_run.completed_at.isoformat()
                    if latest_run and latest_run.completed_at
                    else None
                ),
            })

        return refresh_status
