
from app.extensions import db
from datetime import datetime, timezone


def utc_now():
    return datetime.now(timezone.utc)


class RetailerListing(db.Model):
    __tablename__ = "retailer_listings"

    id = db.Column(db.Integer, primary_key=True)

    variant_id = db.Column(
        db.Integer,
        db.ForeignKey("product_variants.id"),
        nullable=False,
        index=True
    )

    retailer_id = db.Column(
        db.Integer,
        db.ForeignKey("retailers.id"),
        nullable=False,
        index=True
    )

    retailer_product_id = db.Column(
        db.String(150),
        nullable=True
    )

    product_url = db.Column(
        db.String(1000),
        nullable=False
    )

    image_url = db.Column(db.String(1000), nullable=True)

    seller = db.Column(db.String(200), nullable=True)

    rating = db.Column(db.Numeric(3, 2), nullable=True)

    review_count = db.Column(db.Integer, nullable=True)

    is_active = db.Column(
        db.Boolean,
        default=True,
        nullable=False
    )

    last_seen_at = db.Column(
        db.DateTime(timezone=True),
        nullable=True
    )

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=utc_now,
        nullable=False
    )

    updated_at = db.Column(
        db.DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
        nullable=False
    )

    variant = db.relationship(
        "ProductVariant",
        back_populates="listings"
    )

    retailer = db.relationship(
        "Retailer",
        back_populates="listings"
    )

    price_records = db.relationship(
        "PriceRecord",
        back_populates="listing",
        cascade="all, delete-orphan"
    )

    offers = db.relationship(
        "Offer",
        back_populates="listing",
        cascade="all, delete-orphan"
    )

    __table_args__ = (
        db.UniqueConstraint(
            "retailer_id",
            "product_url",
            name="uq_retailer_product_url"
        ),
    )

    def __repr__(self):
        return f"<RetailerListing {self.id}>"
