
from app.extensions import db
from datetime import datetime, timezone


def utc_now():
    return datetime.now(timezone.utc)


class Product(db.Model):
    __tablename__ = "products"

    id = db.Column(db.Integer, primary_key=True)

    brand = db.Column(db.String(100), nullable=False, index=True)
    model = db.Column(db.String(200), nullable=False, index=True)
    model_number = db.Column(db.String(100), nullable=True)

    description = db.Column(db.Text, nullable=True)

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

    variants = db.relationship(
        "ProductVariant",
        back_populates="product",
        cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<Product {self.brand} {self.model}>"


class ProductVariant(db.Model):
    __tablename__ = "product_variants"

    id = db.Column(db.Integer, primary_key=True)

    product_id = db.Column(
        db.Integer,
        db.ForeignKey("products.id", ondelete="CASCADE"),
        nullable=False
    )

    storage_gb = db.Column(db.Integer, nullable=True)
    colour = db.Column(db.String(100), nullable=True)
    variant_identifier = db.Column(db.String(150), nullable=True)

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=utc_now,
        nullable=False
    )

    product = db.relationship(
        "Product",
        back_populates="variants"
    )

    listings = db.relationship(
        "RetailerListing",
        back_populates="variant"
    )

    __table_args__ = (
        db.UniqueConstraint(
            "product_id",
            "storage_gb",
            "colour",
            name="uq_product_variant"
        ),
    )

    def __repr__(self):
        return f"<ProductVariant {self.storage_gb}GB {self.colour}>"
