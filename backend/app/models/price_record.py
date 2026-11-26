
from app.extensions import db
from datetime import datetime, timezone


def utc_now():
    return datetime.now(timezone.utc)


class PriceRecord(db.Model):
    __tablename__ = "price_records"

    id = db.Column(db.Integer, primary_key=True)

    listing_id = db.Column(
        db.Integer,
        db.ForeignKey("retailer_listings.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    scrape_run_id = db.Column(
        db.Integer,
        db.ForeignKey("scrape_runs.id"),
        nullable=True
    )

    currency = db.Column(
        db.String(3),
        default="INR",
        nullable=False
    )

    mrp = db.Column(db.Numeric(12, 2), nullable=True)

    selling_price = db.Column(
        db.Numeric(12, 2),
        nullable=False
    )

    discount_amount = db.Column(
        db.Numeric(12, 2),
        nullable=True
    )

    discount_percentage = db.Column(
        db.Numeric(5, 2),
        nullable=True
    )

    availability = db.Column(
        db.String(50),
        nullable=True
    )

    scraped_at = db.Column(
        db.DateTime(timezone=True),
        default=utc_now,
        nullable=False,
        index=True
    )

    listing = db.relationship(
        "RetailerListing",
        back_populates="price_records"
    )

    scrape_run = db.relationship(
        "ScrapeRun",
        back_populates="price_records"
    )

    __table_args__ = (
        db.CheckConstraint(
            "selling_price >= 0",
            name="ck_price_non_negative"
        ),
        db.CheckConstraint(
            "mrp IS NULL OR mrp >= 0",
            name="ck_mrp_non_negative"
        ),
        db.Index(
            "ix_price_listing_scraped",
            "listing_id",
            "scraped_at"
        ),
    )

    def __repr__(self):
        return f"<PriceRecord {self.selling_price}>"
