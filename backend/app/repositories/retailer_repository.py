
from app.extensions import db
from app.models import Retailer


class RetailerRepository:

    @staticmethod
    def get_all_active():
        return (
            Retailer.query
            .filter_by(is_active=True)
            .order_by(Retailer.name.asc())
            .all()
        )

    @staticmethod
    def get_by_code(code):
        return Retailer.query.filter_by(
            code=code
        ).first()

    @staticmethod
    def get_by_id(retailer_id):
        return db.session.get(Retailer, retailer_id)
