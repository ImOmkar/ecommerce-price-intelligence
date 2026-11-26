
import pytest

from app.services.product_normalizer import ProductNormalizer


@pytest.mark.parametrize(
    "product_name, expected",
    [
        (
            "OPPO Find X10 Pro Max 5G (12GB RAM, 512GB Storage)",
            "find x10 pro max"
        ),
        (
            "OPPO Find X10 Pro Max 512GB 5G",
            "find x10 pro max"
        ),
    ]
)
def test_normalize_model_key(product_name, expected):
    result = ProductNormalizer.normalize_model_key(
        product_name,
        brand="OPPO"
    )

    # The first title contains the word 'storage' as a standalone
    # word after the unit is removed. We handle that in the next test.
    assert result == expected


def test_same_model_with_different_titles():
    first = "OPPO Find X10 Pro Max 5G (12GB RAM, 512GB Storage)"
    second = "OPPO Find X10 Pro Max 512GB 5G Smartphone"

    assert ProductNormalizer.are_same_model(
        first,
        second,
        brand="OPPO"
    )


def test_different_models_should_not_match():
    first = "OPPO Find X10 Pro Max 5G"
    second = "OPPO Find X10 Pro 5G"

    assert not ProductNormalizer.are_same_model(
        first,
        second,
        brand="OPPO"
    )


def test_storage_extraction():
    assert ProductNormalizer.extract_storage(
        "OPPO Find X10 Pro Max 512GB"
    ) == 512


def test_colour_normalization():
    assert ProductNormalizer.normalize_colour("Titanium Grey") == "titanium grey"


def test_variant_key():
    result = ProductNormalizer.build_variant_key(
        product_name="OPPO Find X10 Pro Max 5G 512GB",
        brand="OPPO",
        storage_gb=512,
        colour="Titanium Grey"
    )

    assert result == {
        "model_key": "find x10 pro max",
        "storage_gb": 512,
        "colour": "titanium grey",
    }



def test_same_model_different_storage_is_same_model():
    first = "OPPO Find X10 Pro Max 256GB 5G"
    second = "OPPO Find X10 Pro Max 512GB 5G"

    assert ProductNormalizer.are_same_model(
        first, second, brand="OPPO"
    )


def test_different_storage_is_different_variant():
    first = "OPPO Find X10 Pro Max 256GB 5G"
    second = "OPPO Find X10 Pro Max 512GB 5G"

    assert not ProductNormalizer.are_same_variant(
        first,
        second,
        first_storage=256,
        second_storage=512,
        brand="OPPO",
    )


def test_same_storage_and_colour_is_same_variant():
    first = "OPPO Find X10 Pro Max 512GB 5G"
    second = "OPPO Find X10 Pro Max 512GB Smartphone"

    assert ProductNormalizer.are_same_variant(
        first,
        second,
        first_storage=512,
        second_storage=512,
        first_colour="Titanium Grey",
        second_colour="Titanium Grey",
        brand="OPPO",
    )
    
    
def test_extract_model_name_removes_retailer_specifications():
    product_name = (
        "OPPO Find X10 Pro Max 5G "
        "(12GB RAM, 512GB Storage) | "
        "MediaTek Dimensity 9600 Pro | "
        "8000mAh Battery | "
        "IP Rating Not Provided | Titanium Grey"
    )

    result = ProductNormalizer.extract_model_name(
        product_name,
        brand="OPPO",
    )

    assert result == "Find X10 Pro Max"
    
    
def test_extract_model_name_without_pipe_separator():
    result = ProductNormalizer.extract_model_name(
        "Samsung Galaxy S25 Ultra 5G 12GB RAM 256GB Storage",
        brand="Samsung",
    )

    assert result == "Galaxy S25 Ultra"
    
    
def test_normalize_model_key_removes_retailer_specifications():
    product_name = (
        "OPPO Find X10 Pro Max 5G (12GB RAM, 512GB Storage) "
        "| MediaTek Dimensity 9600 Pro "
        "| 8000mAh Battery "
        "| IP Rating Not Provided "
        "| Titanium Grey"
    )

    result = ProductNormalizer.normalize_model_key(
        product_name,
        brand="OPPO",
        colour="Titanium Grey",
    )

    assert result == "find x10 pro max"
