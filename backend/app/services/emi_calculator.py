
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


class EMICalculator:

    @staticmethod
    def calculate(principal, annual_interest_rate, tenure_months):
        """
        Calculate monthly EMI using the reducing balance method.

        Args:
            principal: Loan amount in INR.
            annual_interest_rate: Annual interest rate in percentage.
            tenure_months: Loan tenure in months.

        Returns:
            Dictionary containing EMI and repayment details.
        """

        try:
            principal = Decimal(str(principal))
            annual_interest_rate = Decimal(str(annual_interest_rate))
            tenure_months = int(tenure_months)

        except (InvalidOperation, ValueError, TypeError):
            raise ValueError("Invalid EMI calculation inputs")

        if not principal.is_finite() or not annual_interest_rate.is_finite():
            raise ValueError("EMI inputs must be finite numbers")

        if principal <= 0:
            raise ValueError("Principal must be greater than zero")

        if annual_interest_rate < 0:
            raise ValueError("Interest rate cannot be negative")

        if tenure_months <= 0:
            raise ValueError("Tenure must be greater than zero")

        monthly_rate = annual_interest_rate / Decimal("1200")

        if monthly_rate == 0:
            emi = principal / Decimal(tenure_months)
        else:
            factor = (Decimal("1") + monthly_rate) ** tenure_months

            emi = (
                principal * monthly_rate * factor
                / (factor - Decimal("1"))
            )

        emi = emi.quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP
        )

        total_payable = (
            emi * Decimal(tenure_months)
        ).quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP
        )

        total_interest = (
            total_payable - principal
        ).quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP
        )

        return {
            "principal": float(principal),
            "annual_interest_rate": float(annual_interest_rate),
            "tenure_months": tenure_months,
            "monthly_emi": float(emi),
            "total_payable": float(total_payable),
            "total_interest": float(total_interest),
            "currency": "INR",
        }

    
    @staticmethod
    def calculate_options(
        principal,
        annual_interest_rate,
        tenure_options
    ):
        if not tenure_options:
            raise ValueError("At least one EMI tenure is required")

        results = []

        for tenure in tenure_options:
            result = EMICalculator.calculate(
                principal=principal,
                annual_interest_rate=annual_interest_rate,
                tenure_months=tenure,
            )

            results.append(result)

        return results
