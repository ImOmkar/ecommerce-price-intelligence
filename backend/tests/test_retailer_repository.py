
from app.repositories.retailer_repository import RetailerRepository


def test_get_all_active_retailers(app):
    with app.app_context():
        retailers = RetailerRepository.get_all_active()

        assert len(retailers) == 4

        retailer_codes = {retailer.code for retailer in retailers}

        assert retailer_codes == {
            "croma",
            "vijay_sales",
            "reliance_digital",
            "poorvika",
        }


def test_get_retailer_by_code(app):
    with app.app_context():
        retailer = RetailerRepository.get_by_code("croma")

        assert retailer is not None
        assert retailer.name == "Croma"
