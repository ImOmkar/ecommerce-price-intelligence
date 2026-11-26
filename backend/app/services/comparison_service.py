
from app.services.product_normalizer import ProductNormalizer


class ComparisonService:

    AVAILABILITY_PRIORITY = {
        "in_stock": 0,
        "unknown": 1,
        "out_of_stock": 2,
    }

    @staticmethod
    def _get_effective_price(product):
        """
        Use the verified selling price as the baseline.

        Conditional bank, exchange and cashback offers are not
        deducted because eligibility may vary by customer.
        """
        if product.selling_price is None:
            return None

        price = float(product.selling_price)

        if price <= 0:
            return None

        return round(price, 2)

    @staticmethod
    def _get_variant_key(product):
        variant = ProductNormalizer.build_variant_key(
            product_name=product.product_name,
            brand=product.brand,
            storage_gb=product.storage_gb,
            colour=product.colour,
        )

        return (
            variant["model_key"],
            variant["storage_gb"],
            variant["colour"],
        )

    @classmethod
    def _ranking_key(cls, product):
        availability = (
            product.availability or "unknown"
        ).lower()

        availability_priority = cls.AVAILABILITY_PRIORITY.get(
            availability,
            cls.AVAILABILITY_PRIORITY["unknown"],
        )

        effective_price = cls._get_effective_price(product)

        return (
            availability_priority,
            effective_price if effective_price is not None else float("inf"),
            (product.source or "").lower(),
        )

    @classmethod
    def rank_products(cls, products):
        """
        Rank products within groups of equivalent variants.

        Each product receives comparison metadata. The original
        scraped product fields are preserved.
        """
        groups = {}

        for product in products:
            variant_key = cls._get_variant_key(product)
            groups.setdefault(variant_key, []).append(product)

        for variant_key, group in groups.items():
            ranked_products = sorted(
                group,
                key=cls._ranking_key,
            )

            total_listings = len(ranked_products)

            for rank, product in enumerate(ranked_products, start=1):
                effective_price = cls._get_effective_price(product)

                product.comparison = {
                    "variant_key": {
                        "model": variant_key[0],
                        "storage_gb": variant_key[1],
                        "colour": variant_key[2],
                    },
                    "rank": rank,
                    "total_comparable_listings": total_listings,
                    "effective_price": effective_price,
                    "currency": product.currency or "INR",
                    "is_best_match": rank == 1,
                    "ranking_basis": [
                        "availability",
                        "effective_price",
                    ],
                    "price_basis": (
                        "selling_price"
                        if effective_price is not None
                        else "price_unavailable"
                    ),
                }

        return products
