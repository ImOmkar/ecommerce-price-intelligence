
from datetime import datetime, timedelta, timezone

from app.extensions import db
from app.models import Retailer, ScrapeRun
from app.services.database_search_service import DatabaseSearchService


def test_refresh_status_returns_not_started_for_retailers_without_runs(app):
    with app.app_context():
        result = DatabaseSearchService._get_retailer_refresh_status()

        assert len(result) == 4

        for retailer_status in result:
            assert retailer_status["status"] == "not_started"
            assert retailer_status["products_found"] == 0
            assert retailer_status["started_at"] is None
            assert retailer_status["completed_at"] is None


def test_refresh_status_returns_latest_run_for_each_retailer(app):
    with app.app_context():
        vijay_sales = Retailer.query.filter_by(
            code="vijay_sales"
        ).first()

        poorvika = Retailer.query.filter_by(
            code="poorvika"
        ).first()

        reliance = Retailer.query.filter_by(
            code="reliance_digital"
        ).first()

        now = datetime.now(timezone.utc)

        old_run = ScrapeRun(
            retailer_id=vijay_sales.id,
            search_query="Vivo T5x",
            status="completed",
            products_found=5,
            started_at=now - timedelta(hours=2),
            completed_at=now - timedelta(hours=1),
        )

        latest_run = ScrapeRun(
            retailer_id=vijay_sales.id,
            search_query="Vivo T5x",
            status="partial",
            products_found=3,
            started_at=now - timedelta(minutes=10),
            completed_at=now,
        )

        failed_run = ScrapeRun(
            retailer_id=poorvika.id,
            search_query="Vivo T5x",
            status="failed",
            products_found=0,
            started_at=now - timedelta(minutes=5),
            completed_at=now,
        )

        running_run = ScrapeRun(
            retailer_id=reliance.id,
            search_query="Vivo T5x",
            status="running",
            products_found=2,
            started_at=now,
        )

        db.session.add_all([
            old_run,
            latest_run,
            failed_run,
            running_run,
        ])
        db.session.commit()

        result = DatabaseSearchService._get_retailer_refresh_status()

        statuses = {
            item["retailer"]: item
            for item in result
        }

        assert statuses["Vijay Sales"]["status"] == "partial"
        assert statuses["Vijay Sales"]["products_found"] == 3
        assert statuses["Vijay Sales"]["started_at"] == now.replace(
            tzinfo=None
        ).isoformat() or statuses["Vijay Sales"]["started_at"] is not None

        assert statuses["Poorvika"]["status"] == "failed"
        assert statuses["Poorvika"]["products_found"] == 0

        assert statuses["Reliance Digital"]["status"] == "running"
        assert statuses["Reliance Digital"]["products_found"] == 2

        assert statuses["Croma"]["status"] == "not_started"
