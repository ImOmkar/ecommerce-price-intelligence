
from app import create_app
from app.extensions import db
from app.models import (
    Product,
    ProductVariant,
    RetailerListing,
    PriceRecord,
    ScrapeRun,
)

PRODUCT_URL = (
    "https://www.reliancedigital.in/product/"
    "oppo-reno16c-256-gb-8-gb-ram-stellar-purple-mobile-phone-mr38c9-10252684"
)

app = create_app()

with app.app_context():
    print("\n========== DATABASE COUNTS ==========")

    print("Products:", Product.query.count())
    print("Variants:", ProductVariant.query.count())
    print("Listings:", RetailerListing.query.count())
    print("Price records:", PriceRecord.query.count())
    print("Scrape runs:", ScrapeRun.query.count())

    print("\n========== RELIANCE DIGITAL PRODUCT ==========")

    listing = RetailerListing.query.filter_by(
        product_url=PRODUCT_URL
    ).first()

    if not listing:
        print("Listing not found!")
    else:
        print("Listing ID:", listing.id)
        print("Variant ID:", listing.variant_id)
        print("Retailer ID:", listing.retailer_id)
        print("Retailer Product ID:", listing.retailer_product_id)

        records = (
            PriceRecord.query
            .filter_by(listing_id=listing.id)
            .order_by(PriceRecord.scraped_at.asc())
            .all()
        )

        print("\nPrice history records:", len(records))

        for record in records:
            print({
                "price_record_id": record.id,
                "selling_price": record.selling_price,
                "mrp": record.mrp,
                "scraped_at": record.scraped_at,
                "scrape_run_id": record.scrape_run_id,
            })

    print("\n========== RECENT SCRAPE RUNS ==========")

    runs = (
        ScrapeRun.query
        .order_by(ScrapeRun.id.desc())
        .limit(5)
        .all()
    )

    for run in runs:
        print({
            "id": run.id,
            "retailer_id": run.retailer_id,
            "status": run.status,
            "products_found": run.products_found,
        })
