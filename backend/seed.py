
from app import create_app
from app.extensions import db
from app.models import Retailer


RETAILERS = [
    {
        "name": "Croma",
        "code": "croma",
        "website_url": "https://www.croma.com",
    },
    {
        "name": "Vijay Sales",
        "code": "vijay_sales",
        "website_url": "https://www.vijaysales.com",
    },
    {
        "name": "Reliance Digital",
        "code": "reliance_digital",
        "website_url": "https://www.reliancedigital.in",
    },
    {
        "name": "Poorvika",
        "code": "poorvika",
        "website_url": "https://www.poorvika.com",
    },
]


def seed_retailers():
    app = create_app()

    with app.app_context():
        try:
            for retailer_data in RETAILERS:
                retailer = Retailer.query.filter_by(
                    code=retailer_data["code"]
                ).first()

                if retailer:
                    print(
                        f"Already exists: {retailer_data['name']}"
                    )
                    continue

                retailer = Retailer(**retailer_data)
                db.session.add(retailer)

                print(
                    f"Added: {retailer_data['name']}"
                )

            db.session.commit()
            print("Retailer seeding completed.")

        except Exception:
            db.session.rollback()
            raise


if __name__ == "__main__":
    seed_retailers()
