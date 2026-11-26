
from app.extensions import db
from datetime import datetime, timezone
import uuid


def utc_now():
    return datetime.now(timezone.utc)


class ScrapeRun(db.Model):
    __tablename__ = "scrape_runs"

    id = db.Column(db.Integer, primary_key=True)

    crawl_id = db.Column(
        db.String(36),
        unique=True,
        default=lambda: str(uuid.uuid4()),
        nullable=False
    )

    retailer_id = db.Column(
        db.Integer,
        db.ForeignKey("retailers.id"),
        nullable=False,
        index=True
    )

    search_query = db.Column(
        db.String(250),
        nullable=True
    )

    status = db.Column(
        db.String(30),
        default="running",
        nullable=False
    )

    products_found = db.Column(
        db.Integer,
        default=0,
        nullable=False
    )

    error_message = db.Column(db.Text, nullable=True)

    started_at = db.Column(
        db.DateTime(timezone=True),
        default=utc_now,
        nullable=False
    )

    completed_at = db.Column(
        db.DateTime(timezone=True),
        nullable=True
    )

    retailer = db.relationship(
        "Retailer",
        back_populates="scrape_runs"
    )

    price_records = db.relationship(
        "PriceRecord",
        back_populates="scrape_run"
    )

    offers = db.relationship(
        "Offer",
        back_populates="scrape_run"
    )

    def __repr__(self):
        return f"<ScrapeRun {self.crawl_id}>"
