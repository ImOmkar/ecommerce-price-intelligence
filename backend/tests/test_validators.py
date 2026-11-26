from app.utils.validators import SearchRequestValidator


def test_valid_search_request():
    data = {
        "model": "iPhone 17",
        "storage_gb": 256,
        "colour": "Black",
        "budget": 80000
    }

    assert SearchRequestValidator.validate(data) == {}


def test_missing_model():
    data = {"storage_gb": 256}

    errors = SearchRequestValidator.validate(data)

    assert "model" in errors


def test_invalid_storage():
    data = {
        "model": "Samsung Galaxy S25",
        "storage_gb": "256GB"
    }

    errors = SearchRequestValidator.validate(data)

    assert "storage_gb" in errors


def test_invalid_budget():
    data = {
        "model": "OnePlus 13",
        "budget": -100
    }

    errors = SearchRequestValidator.validate(data)

    assert "budget" in errors


def test_non_object_request():
    errors = SearchRequestValidator.validate(["iPhone 17"])

    assert "request" in errors
    
    
    
def test_valid_down_payment():
    data = {
        "model": "Vivo T5x",
        "down_payment": 5000,
    }

    assert SearchRequestValidator.validate(data) == {}


def test_zero_down_payment_is_valid():
    data = {
        "model": "Vivo T5x",
        "down_payment": 0,
    }

    assert SearchRequestValidator.validate(data) == {}


def test_negative_down_payment_is_invalid():
    data = {
        "model": "Vivo T5x",
        "down_payment": -100,
    }

    errors = SearchRequestValidator.validate(data)

    assert "down_payment" in errors


def test_non_numeric_down_payment_is_invalid():
    data = {
        "model": "Vivo T5x",
        "down_payment": "5000",
    }

    errors = SearchRequestValidator.validate(data)

    assert "down_payment" in errors


def test_boolean_down_payment_is_invalid():
    data = {
        "model": "Vivo T5x",
        "down_payment": True,
    }

    errors = SearchRequestValidator.validate(data)

    assert "down_payment" in errors
