
from app.extensions import db
from datetime import datetime, timezone


def utc_now():
    return datetime.now(timezone.utc)


class Retailer(db.Model):
    __tablename__ = "retailers"

    id = db.Column(db.Integer, primary_key=True)

    name = db.Column(
        db.String(100),
        unique=True,
        nullable=False
    )

    code = db.Column(
        db.String(50),
        unique=True,
        nullable=False
    )

    website_url = db.Column(db.String(500), nullable=True)

    is_active = db.Column(
        db.Boolean,
        default=True,
        nullable=False
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=utc_now,
        nullable=False
    )

    listings = db.relationship(
        "RetailerListing",
        back_populates="retailer"
    )

    scrape_runs = db.relationship(
        "ScrapeRun",
        back_populates="retailer"
    )

    def __repr__(self):
        return f"<Retailer {self.name}>"
