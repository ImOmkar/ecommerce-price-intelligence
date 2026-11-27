
import re
import unicodedata
from difflib import SequenceMatcher

class ProductNormalizer:
    
    @classmethod
    def extract_model_name(cls, product_name, brand=None):
        """
        Extract the core model name from a retailer product title.
        Keep the original product title separately.
        """
        if not product_name:
            return ""

        model_name = str(product_name).strip()

        # Retailer titles often append specifications after pipe separators.
        model_name = model_name.split("|", 1)[0].strip()

        # Remove specifications commonly enclosed in parentheses.
        model_name = re.sub(r"\([^)]*\)", " ", model_name)

        # Remove brand from the beginning.
        if brand:
            model_name = re.sub(
                rf"^\s*{re.escape(brand)}\s+",
                "",
                model_name,
                flags=re.IGNORECASE,
            )

        # Remove storage and RAM specifications.
        model_name = re.sub(
            r"\b\d+\s*(?:gb|tb)\s*(?:ram|storage|rom)\b",
            " ",
            model_name,
            flags=re.IGNORECASE,
        )

        # Remove connectivity labels.
        model_name = re.sub(
            r"\b(?:5g|4g|lte)\b",
            " ",
            model_name,
            flags=re.IGNORECASE,
        )

        # Normalize whitespace and trailing punctuation.
        model_name = re.sub(r"\s+", " ", model_name).strip()
        model_name = model_name.strip(" -|,:")

        return model_name
    
    @classmethod
    def are_same_variant(
        cls,
        first_name,
        second_name,
        first_storage=None,
        second_storage=None,
        first_colour=None,
        second_colour=None,
        brand=None,
    ):
        if not cls.are_same_model(first_name, second_name, brand):
            return False

        # Storage must match when both values are known.
        if (
            first_storage is not None
            and second_storage is not None
            and first_storage != second_storage
        ):
            return False

        # Colour must match when both values are known.
        first_colour_key = cls.normalize_colour(first_colour)
        second_colour_key = cls.normalize_colour(second_colour)

        if first_colour_key and second_colour_key:
            if first_colour_key != second_colour_key:
                return False

        return True
    
    # @staticmethod
    # def _extract_model_tokens(value, brand=None):
    #     if not value:
    #         return set()

    #     value = ProductNormalizer.normalize_text(value)

    #     if brand:
    #         normalized_brand = ProductNormalizer.normalize_text(brand)
    #         value = re.sub(
    #             rf"\b{re.escape(normalized_brand)}\b",
    #             " ",
    #             value
    #         )

    #     # Remove storage, RAM and network specifications.
    #     value = re.sub(r"\b\d+\s*gb\b", " ", value)
    #     value = re.sub(r"\b\d+\s*tb\b", " ", value)
    #     value = re.sub(r"\b\d+\s*ram\b", " ", value)
    #     value = re.sub(r"\b\d+\s*g\b", " ", value)

    #     # Remove common retailer-specific descriptive terms.
    #     ignored_words = {
    #         "smartphone",
    #         "mobile",
    #         "phone",
    #         "device",
    #         "handset",
    #         "with",
    #         "and",
    #         "the",
    #         "new",
    #         "official",
    #         "ram",
    #         "storage",
    #         "gb",
    #         "tb",
    #     }

    #     tokens = set(value.split())

    #     return tokens - ignored_words

    # @staticmethod
    # def are_same_model(first, second, brand=None):
    #     first_tokens = ProductNormalizer._extract_model_tokens(
    #         first, brand
    #     )
    #     second_tokens = ProductNormalizer._extract_model_tokens(
    #         second, brand
    #     )

    #     if not first_tokens or not second_tokens:
    #         return False

    #     # Exact token match after removing variant and descriptive details.
    #     if first_tokens == second_tokens:
    #         return True

    #     # Similarity check for minor naming differences.
    #     first_normalized = " ".join(sorted(first_tokens))
    #     second_normalized = " ".join(sorted(second_tokens))

    #     similarity = SequenceMatcher(
    #         None,
    #         first_normalized,
    #         second_normalized
    #     ).ratio()

    #     return similarity >= 0.85

    @staticmethod
    def normalize_text(value):
        if not value:
            return ""

        value = unicodedata.normalize("NFKC", str(value))
        value = value.lower().strip()
        value = re.sub(r"[^a-z0-9]+", " ", value)

        return re.sub(r"\s+", " ", value).strip()

    @staticmethod
    def extract_storage(value):
        if not value:
            return None

        match = re.search(
            r"\b(64|128|256|512|1024)\s*gb\b",
            str(value),
            re.IGNORECASE
        )

        if match:
            return int(match.group(1))

        return None

    @staticmethod
    def normalize_colour(value):
        if not value:
            return None

        return ProductNormalizer.normalize_text(value)

    @staticmethod
    def normalize_product_name(value):
        return ProductNormalizer.normalize_text(value)

    @classmethod
    def normalize_model_key(cls, product_name, brand=None, colour=None):
        """
        Generate a canonical model key from a retailer product title.

        Storage, RAM, connectivity and colour information are excluded
        because they belong to the product variant, not the base model.
        """
        

        name = cls.normalize_text(
            cls.extract_model_name(product_name, brand=brand)
        )

        if not name:
            return ""

        # Remove brand from the beginning of the product name.
        normalized_brand = cls.normalize_text(brand)

        if normalized_brand and name.startswith(normalized_brand + " "):
            name = name[len(normalized_brand):].strip()

        # Remove colour when it is supplied separately.
        normalized_colour = cls.normalize_text(colour)

        if normalized_colour:
            name = re.sub(
                rf"\b{re.escape(normalized_colour)}\b",
                " ",
                name
            )

        # Remove RAM specifications.
        name = re.sub(r"\b\d+\s*gb\s*ram\b", " ", name)

        # Remove storage specifications.
        name = re.sub(r"\b\d+\s*(gb|tb)\b", " ", name)

        # Remove common connectivity labels.
        name = re.sub(r"\b(5g|4g|lte)\b", " ", name)

        # Remove generic retailer/product wording.
        generic_terms = {
            "smartphone",
            "smartphones",
            "mobile",
            "mobiles",
            "phone",
            "phones",
            "online",
            "buy",
            "best",
            "price",
            "available",
            "with",
            "ram",
            "storage",
            "gb",
            "tb",
        }

        tokens = [
            token
            for token in name.split()
            if token not in generic_terms
        ]

        return " ".join(tokens).strip()

    @classmethod
    def build_variant_key(
        cls,
        product_name,
        brand=None,
        storage_gb=None,
        colour=None
    ):
        """
        Return the canonical identity of a specific product variant.
        """

        model_key = cls.normalize_model_key(
            product_name=product_name,
            brand=brand,
            colour=colour
        )

        normalized_colour = cls.normalize_colour(colour)

        return {
            "model_key": model_key,
            "storage_gb": storage_gb or cls.extract_storage(product_name),
            "colour": normalized_colour,
        }

    @classmethod
    def are_same_model(cls, first_name, second_name, brand=None):
        """
        Exact canonical comparison.

        We intentionally avoid fuzzy matching here to prevent
        accidentally merging different phone models.
        """

        first_key = cls.normalize_model_key(first_name, brand)
        second_key = cls.normalize_model_key(second_name, brand)

        return bool(first_key) and first_key == second_key
