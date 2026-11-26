
from flask import Blueprint, jsonify

from app.extensions import db
from app.models import (
    Product,
    ProductVariant,
    RetailerListing,
    PriceRecord,
)

price_history_bp = Blueprint("price_history", __name__)


def serialize_price_record(record):
    scrape_run = record.scrape_run

    return {
        "price_record_id": record.id,
        "currency": record.currency,
        "mrp": (
            float(record.mrp)
            if record.mrp is not None else None
        ),
        "selling_price": float(record.selling_price),
        "discount_amount": (
            float(record.discount_amount)
            if record.discount_amount is not None else None
        ),
        "discount_percentage": (
            float(record.discount_percentage)
            if record.discount_percentage is not None else None
        ),
        "availability": record.availability,
        "scraped_at": record.scraped_at.isoformat(),
        "scrape_run": (
            {
                "id": scrape_run.id,
                "crawl_id": str(scrape_run.crawl_id),
                "status": scrape_run.status,
                "started_at": (
                    scrape_run.started_at.isoformat()
                    if scrape_run.started_at else None
                ),
                "completed_at": (
                    scrape_run.completed_at.isoformat()
                    if scrape_run.completed_at else None
                ),
            }
            if scrape_run else None
        ),
    }


@price_history_bp.route(
    "/api/price-history/<int:product_id>",
    methods=["GET"]
)
def get_price_history(product_id):

    product = db.session.get(Product, product_id)

    if not product:
        return jsonify({
            "success": False,
            "message": "Product not found"
        }), 404

    records = (
        db.session.query(PriceRecord)
        .join(
            RetailerListing,
            PriceRecord.listing_id == RetailerListing.id
        )
        .join(
            ProductVariant,
            RetailerListing.variant_id == ProductVariant.id
        )
        .filter(
            ProductVariant.product_id == product_id
        )
        .order_by(
            PriceRecord.scraped_at.asc()
        )
        .all()
    )

    retailer_groups = {}

    for record in records:
        listing = record.listing
        retailer = listing.retailer
        variant = listing.variant

        retailer_data = retailer_groups.setdefault(
            retailer.id,
            {
                "retailer_id": retailer.id,
                "retailer": retailer.name,
                "listings": {}
            }
        )

        listing_data = retailer_data["listings"].setdefault(
            listing.id,
            {
                "listing_id": listing.id,
                "retailer_product_id": listing.retailer_product_id,
                "product_url": listing.product_url,
                "image_url": listing.image_url,
                "variant": {
                    "variant_id": variant.id,
                    "storage_gb": variant.storage_gb,
                    "colour": variant.colour,
                },
                "price_history": []
            }
        )

        listing_data["price_history"].append(
            serialize_price_record(record)
        )

    retailers = []

    for retailer_data in retailer_groups.values():
        retailer_data["listings"] = list(
            retailer_data["listings"].values()
        )
        retailers.append(retailer_data)

    return jsonify({
        "success": True,
        "data": {
            "product": {
                "id": product.id,
                "brand": product.brand,
                "model": product.model,
                "model_number": product.model_number,
            },
            "total_records": len(records),
            "retailers": retailers,
        }
    }), 200
