from app.extensions import db
from app.models import Retailer, RetailerListing, PriceRecord, ScrapeRun, Offer
from app.scrapers.schemas import ScrapedProduct, ScrapedOffer
from app.services.product_persistence_service import ProductPersistenceService


def make_scraped_product(
    price=199999,
    url="https://example.com/p/oppo-find-x10",
):
    return ScrapedProduct(
        product_name=(
            "OPPO Find X10 Pro Max 5G "
            "(12GB RAM, 512GB Storage) Titanium Grey"
        ),
        product_url=url,
        source="Vijay Sales",
        brand="OPPO",
        storage_gb=512,
        colour="Titanium Grey",
        mrp=239999,
        selling_price=price,
        availability="unknown",
        emi_available=True
    )


def make_scraped_offer(discount_amount=2000):
    return ScrapedOffer(
        offer_type="bank_offer",
        offer_text="10% instant discount on HDFC Credit Cards",
        bank="HDFC",
        discount_amount=discount_amount,
        discount_percentage=10,
        min_transaction_amount=10000,
        max_discount=2000,
        emi_available=False,
        source_url="https://example.com/offers/hdfc"
    )


def test_persist_creates_listing_and_price_record(app):
    retailer = Retailer.query.filter_by(code="vijay_sales").first()

    result = ProductPersistenceService.persist_retailer_results(
        retailer=retailer,
        search_query="OPPO Find X10 Pro Max",
        scraped_products=[make_scraped_product()]
    )

    assert result["status"] == "completed"
    assert result["products_found"] == 1

    assert RetailerListing.query.count() == 1
    assert PriceRecord.query.count() == 1
    assert ScrapeRun.query.count() == 1


def test_repeated_scrape_updates_listing_but_keeps_price_history(app):
    retailer = Retailer.query.filter_by(code="vijay_sales").first()

    first_result = ProductPersistenceService.persist_retailer_results(
        retailer=retailer,
        search_query="OPPO Find X10 Pro Max",
        scraped_products=[
            make_scraped_product(price=199999)
        ]
    )

    second_result = ProductPersistenceService.persist_retailer_results(
        retailer=retailer,
        search_query="OPPO Find X10 Pro Max",
        scraped_products=[
            make_scraped_product(
                price=189999,
                url="https://example.com/p/oppo-find-x10/"
            )
        ]
    )

    listing = RetailerListing.query.one()
    price_records = PriceRecord.query.order_by(
        PriceRecord.id.asc()
    ).all()

    assert first_result["status"] == "completed"
    assert second_result["status"] == "completed"

    # Same retailer + normalized URL means one listing.
    assert RetailerListing.query.count() == 1

    # Both scrape observations remain in price history.
    assert len(price_records) == 2
    assert price_records[0].selling_price == 199999
    assert price_records[1].selling_price == 189999

    # Each search has its own scrape run.
    assert ScrapeRun.query.count() == 2

    assert listing.id == price_records[0].listing_id
    assert listing.id == price_records[1].listing_id


def test_persistence_calculates_discount(app):
    retailer = Retailer.query.filter_by(code="vijay_sales").first()

    ProductPersistenceService.persist_retailer_results(
        retailer=retailer,
        search_query="OPPO Find X10 Pro Max",
        scraped_products=[make_scraped_product(price=199999)]
    )

    price_record = PriceRecord.query.one()

    assert price_record.discount_amount == 40000
    assert round(float(price_record.discount_percentage), 2) == 16.67


def test_invalid_product_does_not_block_valid_products(app):
    retailer = Retailer.query.filter_by(code="vijay_sales").first()

    invalid_product = make_scraped_product()
    invalid_product.product_url = ""

    result = ProductPersistenceService.persist_retailer_results(
        retailer=retailer,
        search_query="OPPO Find X10 Pro Max",
        scraped_products=[
            invalid_product,
            make_scraped_product()
        ]
    )

    assert result["status"] == "partial"
    assert result["products_found"] == 1
    assert len(result["errors"]) == 1

    assert RetailerListing.query.count() == 1
    assert PriceRecord.query.count() == 1
    assert ScrapeRun.query.count() == 1
    
    

def test_persist_product_saves_retailer_product_id(app):
    retailer = Retailer.query.filter_by(code="vijay_sales").first()

    product = make_scraped_product()
    product.retailer_product_id = "P262200"

    ProductPersistenceService.persist_retailer_results(
        retailer=retailer,
        search_query="OPPO Find X10 Pro Max",
        scraped_products=[product]
    )

    listing = RetailerListing.query.one()

    assert listing.retailer_product_id == "P262200"



def test_persist_creates_offer_linked_to_listing_and_scrape_run(app):
    retailer = Retailer.query.filter_by(code="vijay_sales").first()

    product = make_scraped_product()
    product.offers = [make_scraped_offer()]

    result = ProductPersistenceService.persist_retailer_results(
        retailer=retailer,
        search_query="OPPO Find X10 Pro Max",
        scraped_products=[product]
    )

    offer = Offer.query.one()
    listing = RetailerListing.query.one()
    scrape_run = ScrapeRun.query.one()

    assert result["status"] == "completed"
    assert Offer.query.count() == 1

    assert offer.listing_id == listing.id
    assert offer.scrape_run_id == scrape_run.id

    assert offer.offer_type == "bank_offer"
    assert offer.bank == "HDFC"
    assert offer.discount_amount == 2000
    assert offer.discount_percentage == 10


def test_repeated_scrape_updates_existing_offer(app):
    retailer = Retailer.query.filter_by(code="vijay_sales").first()

    first_product = make_scraped_product()
    first_product.offers = [make_scraped_offer(discount_amount=2000)]

    second_product = make_scraped_product(price=189999)
    second_product.offers = [make_scraped_offer(discount_amount=2500)]

    ProductPersistenceService.persist_retailer_results(
        retailer=retailer,
        search_query="OPPO Find X10 Pro Max",
        scraped_products=[first_product]
    )

    ProductPersistenceService.persist_retailer_results(
        retailer=retailer,
        search_query="OPPO Find X10 Pro Max",
        scraped_products=[second_product]
    )

    offer = Offer.query.one()

    assert Offer.query.count() == 1
    assert offer.discount_amount == 2500

    # The latest scrape run should be associated with the updated offer.
    latest_scrape_run = ScrapeRun.query.order_by(
        ScrapeRun.id.desc()
    ).first()

    assert offer.scrape_run_id == latest_scrape_run.id


def test_empty_offers_do_not_create_offer_records(app):
    retailer = Retailer.query.filter_by(code="vijay_sales").first()

    product = make_scraped_product()
    product.offers = []

    result = ProductPersistenceService.persist_retailer_results(
        retailer=retailer,
        search_query="OPPO Find X10 Pro Max",
        scraped_products=[product]
    )

    assert result["status"] == "completed"
    assert RetailerListing.query.count() == 1
    assert PriceRecord.query.count() == 1
    assert Offer.query.count() == 0
