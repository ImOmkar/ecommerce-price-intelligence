
import pytest

from app.services.emi_calculator import EMICalculator


def test_standard_emi_calculation():
    result = EMICalculator.calculate(
        principal=50000,
        annual_interest_rate=12,
        tenure_months=12,
    )

    assert result["monthly_emi"] == 4442.44
    assert result["total_payable"] == 53309.28
    assert result["total_interest"] == 3309.28


def test_zero_interest_emi():
    result = EMICalculator.calculate(
        principal=12000,
        annual_interest_rate=0,
        tenure_months=12,
    )

    assert result["monthly_emi"] == 1000.00
    assert result["total_payable"] == 12000.00
    assert result["total_interest"] == 0.00


def test_invalid_principal():
    with pytest.raises(ValueError):
        EMICalculator.calculate(0, 12, 12)


def test_negative_interest_rate():
    with pytest.raises(ValueError):
        EMICalculator.calculate(50000, -5, 12)


def test_invalid_tenure():
    with pytest.raises(ValueError):
        EMICalculator.calculate(50000, 12, 0)


def test_invalid_input():
    with pytest.raises(ValueError):
        EMICalculator.calculate("invalid", 12, 12)
