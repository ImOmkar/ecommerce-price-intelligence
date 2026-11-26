
from flask import Blueprint, jsonify
from sqlalchemy import func

from app.extensions import db
from app.models import (
    Product,
    ProductVariant,
    RetailerListing,
    PriceRecord,
    Offer,
)

product_bp = Blueprint("product", __name__)


def serialize_offer(offer):
    return {
        "id": offer.id,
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


def serialize_listing(listing):
    latest_price = (
        PriceRecord.query
        .filter_by(listing_id=listing.id)
        .order_by(
            PriceRecord.scraped_at.desc(),
            PriceRecord.id.desc()
        )
        .first()
    )

    offers = (
        Offer.query
        .filter_by(
            listing_id=listing.id,
            is_active=True
        )
        .order_by(Offer.scraped_at.desc())
        .all()
    )

    return {
        "listing_id": listing.id,
        "retailer": {
            "id": listing.retailer.id,
            "name": listing.retailer.name,
            "code": listing.retailer.code,
            "website_url": listing.retailer.website_url,
        },
        "retailer_product_id": listing.retailer_product_id,
        "product_url": listing.product_url,
        "image_url": listing.image_url,
        "seller": listing.seller,
        "rating": (
            float(listing.rating)
            if listing.rating is not None else None
        ),
        "review_count": listing.review_count,
        "is_active": listing.is_active,
        "last_seen_at": (
            listing.last_seen_at.isoformat()
            if listing.last_seen_at else None
        ),
        "latest_price": (
            {
                "price_record_id": latest_price.id,
                "currency": latest_price.currency,
                "mrp": (
                    float(latest_price.mrp)
                    if latest_price.mrp is not None else None
                ),
                "selling_price": float(latest_price.selling_price),
                "discount_amount": (
                    float(latest_price.discount_amount)
                    if latest_price.discount_amount is not None else None
                ),
                "discount_percentage": (
                    float(latest_price.discount_percentage)
                    if latest_price.discount_percentage is not None else None
                ),
                "availability": latest_price.availability,
                "scraped_at": latest_price.scraped_at.isoformat(),
            }
            if latest_price else None
        ),
        "offers": [
            serialize_offer(offer)
            for offer in offers
        ],
    }


@product_bp.route(
    "/api/product/<int:product_id>",
    methods=["GET"]
)
def get_product_details(product_id):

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

    variant_data = []

    for variant in variants:
        listings = (
            RetailerListing.query
            .filter_by(variant_id=variant.id)
            .order_by(RetailerListing.id.asc())
            .all()
        )

        variant_data.append({
            "variant_id": variant.id,
            "storage_gb": variant.storage_gb,
            "colour": variant.colour,
            "variant_identifier": variant.variant_identifier,
            "listings": [
                serialize_listing(listing)
                for listing in listings
            ],
        })

    total_listings = sum(
        len(variant["listings"])
        for variant in variant_data
    )

    return jsonify({
        "success": True,
        "data": {
            "product": {
                "id": product.id,
                "brand": product.brand,
                "model": product.model,
                "model_number": product.model_number,
                "description": product.description,
                "created_at": product.created_at.isoformat(),
                "updated_at": product.updated_at.isoformat(),
            },
            "total_variants": len(variant_data),
            "total_listings": total_listings,
            "variants": variant_data,
        }
    }), 200
