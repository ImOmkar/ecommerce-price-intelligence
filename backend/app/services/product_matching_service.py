
from app.extensions import db
from app.models import Product, ProductVariant
from app.services.product_normalizer import ProductNormalizer


class ProductMatchingService:

    @staticmethod
    def _get_model_key(scraped_product):
        model_name = scraped_product.product_name

        return ProductNormalizer.normalize_model_key(
            model_name,
            brand=scraped_product.brand,
            colour=scraped_product.colour,
        )

    @staticmethod
    def _find_product(scraped_product, model_key):
        brand = (scraped_product.brand or "").strip()

        if not brand or not model_key:
            raise ValueError(
                "Product brand and model information are required."
            )

        existing_products = Product.query.filter(
            db.func.lower(Product.brand) == brand.lower()
        ).all()

        for product in existing_products:
            # Do not merge products when both model numbers are known
            # but different.
            if (
                product.model_number
                and scraped_product.model_number
                and product.model_number.strip().lower()
                != scraped_product.model_number.strip().lower()
            ):
                continue

            if ProductNormalizer.are_same_model(
                product.model,
                model_key,
                brand=brand,
            ):
                return product

        return None

    @staticmethod
    def _find_variant(product, scraped_product):
        storage = scraped_product.storage_gb
        colour = scraped_product.colour
        variant_identifier = scraped_product.model_number

        existing_variants = ProductVariant.query.filter_by(
            product_id=product.id
        ).all()

        # A matching retailer-provided variant identifier can help
        # identify a variant even when some attributes are missing.
        if variant_identifier:
            for variant in existing_variants:
                if (
                    variant.variant_identifier
                    and variant.variant_identifier.strip().lower()
                    == variant_identifier.strip().lower()
                ):
                    return variant

        # Without both storage and colour, avoid guessing.
        if storage is None or not colour:
            return None

        normalized_colour = ProductNormalizer.normalize_colour(colour)

        for variant in existing_variants:
            existing_colour = ProductNormalizer.normalize_colour(
                variant.colour
            )

            if (
                variant.storage_gb == storage
                and existing_colour == normalized_colour
            ):
                return variant

        return None

    @classmethod
    def match_or_create(cls, scraped_product):
        """
        Find or create a Product and ProductVariant.

        Returns:
            tuple: (product, variant)
        """

        model_key = cls._get_model_key(scraped_product)

        if not scraped_product.brand or not model_key:
            raise ValueError(
                "Cannot match a product without brand and model."
            )

        product = cls._find_product(
            scraped_product,
            model_key,
        )

        if product is None:
            product = Product(
                brand=scraped_product.brand.strip(),
                model=model_key,
                model_number=scraped_product.model_number,
            )

            db.session.add(product)
            db.session.flush()

        variant = cls._find_variant(
            product,
            scraped_product,
        )

        if variant is None:
            variant = ProductVariant(
                product_id=product.id,
                storage_gb=scraped_product.storage_gb,
                colour=scraped_product.colour,
                variant_identifier=scraped_product.model_number,
            )

            db.session.add(variant)
            db.session.flush()

        return product, variant
