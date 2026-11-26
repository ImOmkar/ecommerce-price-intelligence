import pytest

from app import create_app
from app.extensions import db
from app.models import Retailer


class TestConfig:
    TESTING = True
    SECRET_KEY = "test-secret"
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    FRONTEND_URL = "http://localhost:5173"


@pytest.fixture
def app():
    app = create_app(TestConfig)

    with app.app_context():
        db.create_all()

        db.session.add_all([
            Retailer(
                name="Croma",
                code="croma",
                website_url="https://www.croma.com"
            ),
            Retailer(
                name="Vijay Sales",
                code="vijay_sales",
                website_url="https://www.vijaysales.com"
            ),
            Retailer(
                name="Reliance Digital",
                code="reliance_digital",
                website_url="https://www.reliancedigital.in"
            ),
            Retailer(
                name="Poorvika",
                code="poorvika",
                website_url="https://www.poorvika.com"
            ),
        ])

        db.session.commit()

        yield app

        db.session.remove()
        db.drop_all()
