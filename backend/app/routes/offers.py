
from flask import Blueprint, jsonify

from app.extensions import db
from app.models import Product, ProductVariant, RetailerListing, Offer

offers_bp = Blueprint("offers", __name__)


def serialize_offer(offer):
    return {
        "id": offer.id,
        "scrape_run_id": offer.scrape_run_id,
        "offer_type": offer.offer_type,
        "bank": offer.bank,
        "offer_text": offer.offer_text,
        "discount_amount": (
            float(offer.discount_amount)
            if offer.discount_amount is not None else None
        ),
        "discount_percentage": (
            float(offer.discount_percentage)
            if offer.discount_percentage is not None else None
        ),
        "min_transaction_amount": (
            float(offer.min_transaction_amount)
            if offer.min_transaction_amount is not None else None
        ),
        "max_discount": (
            float(offer.max_discount)
            if offer.max_discount is not None else None
        ),
        "emi_available": offer.emi_available,
        "emi_tenure_months": offer.emi_tenure_months,
        "emi_interest_rate": (
            float(offer.emi_interest_rate)
            if offer.emi_interest_rate is not None else None
        ),
        "terms": offer.terms,
        "source_url": offer.source_url,
        "valid_from": (
            offer.valid_from.isoformat()
            if offer.valid_from else None
        ),
        "valid_until": (
            offer.valid_until.isoformat()
            if offer.valid_until else None
        ),
        "scraped_at": offer.scraped_at.isoformat(),
    }


@offers_bp.route("/api/offers/<int:product_id>", methods=["GET"])
def get_product_offers(product_id):
    product = db.session.get(Product, product_id)

    if not product:
        return jsonify({
            "success": False,
            "message": "Product not found"
        }), 404

    variants = (
        ProductVariant.query
        .filter_by(product_id=product_id)
        .order_by(ProductVariant.id.asc())
        .all()
    )

    listings_data = []
    total_offers = 0

    for variant in variants:
        listings = (
            RetailerListing.query
            .filter_by(variant_id=variant.id)
            .order_by(RetailerListing.id.asc())
            .all()
        )

        for listing in listings:
            offers = (
                Offer.query
                .filter_by(listing_id=listing.id, is_active=True)
                .order_by(Offer.scraped_at.desc())
                .all()
            )

            serialized_offers = [
                serialize_offer(offer) for offer in offers
            ]

            total_offers += len(serialized_offers)

            listings_data.append({
                "listing_id": listing.id,
                "retailer": {
                    "id": listing.retailer.id,
                    "name": listing.retailer.name,
                    "code": listing.retailer.code,
                },
                "variant": {
                    "variant_id": variant.id,
                    "storage_gb": variant.storage_gb,
                    "colour": variant.colour,
                },
                "product_url": listing.product_url,
                "offers": serialized_offers,
                "total_offers": len(serialized_offers),
            })

    return jsonify({
        "success": True,
        "data": {
            "product": {
                "id": product.id,
                "brand": product.brand,
                "model": product.model,
            },
            "total_listings": len(listings_data),
            "total_offers": total_offers,
            "listings": listings_data,
        }
    }), 200
