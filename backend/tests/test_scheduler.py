
from flask import Flask

from app.jobs.scheduler import create_scheduler


def test_scheduler_registers_refresh_job():
    app = Flask(__name__)

    app.config.update({
        "SCHEDULER_TIMEZONE": "Asia/Kolkata",
        "SCRAPE_REFRESH_INTERVAL_HOURS": 6,
    })

    scheduler = create_scheduler(app)

    job = scheduler.get_job("retailer_product_refresh")

    assert job is not None
    assert job.name == "Retailer Product Refresh"
    assert job.max_instances == 1
    assert job.coalesce is True

    assert job.trigger.interval.total_seconds() == 6 * 60 * 60

    # The job must not start automatically during configuration.
    assert scheduler.running is False


def test_scheduler_uses_configured_refresh_interval():
    app = Flask(__name__)

    app.config.update({
        "SCHEDULER_TIMEZONE": "Asia/Kolkata",
        "SCRAPE_REFRESH_INTERVAL_HOURS": 3,
    })

    scheduler = create_scheduler(app)

    job = scheduler.get_job("retailer_product_refresh")

    assert job.trigger.interval.total_seconds() == 3 * 60 * 60
