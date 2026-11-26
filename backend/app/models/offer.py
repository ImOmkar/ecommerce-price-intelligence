
from app.extensions import db
from datetime import datetime, timezone


def utc_now():
    return datetime.now(timezone.utc)


class Offer(db.Model):
    __tablename__ = "offers"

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

    offer_type = db.Column(
        db.String(50),
        nullable=False
    )

    bank = db.Column(db.String(100), nullable=True)

    offer_text = db.Column(db.Text, nullable=False)

    discount_amount = db.Column(
        db.Numeric(12, 2),
        nullable=True
    )

    discount_percentage = db.Column(
        db.Numeric(5, 2),
        nullable=True
    )

    min_transaction_amount = db.Column(
        db.Numeric(12, 2),
        nullable=True
    )

    max_discount = db.Column(
        db.Numeric(12, 2),
        nullable=True
    )

    emi_available = db.Column(
        db.Boolean,
        default=False,
        nullable=False
    )

    emi_tenure_months = db.Column(db.Integer, nullable=True)

    emi_interest_rate = db.Column(
        db.Numeric(5, 2),
        nullable=True
    )

    terms = db.Column(db.Text, nullable=True)

    source_url = db.Column(db.String(1000), nullable=True)

    valid_from = db.Column(
        db.DateTime(timezone=True),
        nullable=True
    )

    valid_until = db.Column(
        db.DateTime(timezone=True),
        nullable=True
    )

    is_active = db.Column(
        db.Boolean,
        default=True,
        nullable=False
    )

    scraped_at = db.Column(
        db.DateTime(timezone=True),
        default=utc_now,
        nullable=False
    )

    listing = db.relationship(
        "RetailerListing",
        back_populates="offers"
    )

    scrape_run = db.relationship(
        "ScrapeRun",
        back_populates="offers"
    )

    def __repr__(self):
        return f"<Offer {self.offer_type}>"
