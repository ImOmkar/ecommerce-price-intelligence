
import logging

from app import create_app
from app.jobs.scheduler import create_scheduler


logging.basicConfig(
    level=logging.INFO,
    format=(
        "%(asctime)s | %(levelname)s | "
        "%(name)s | %(message)s"
    ),
)


def main():
    app = create_app()

    if not app.config["SCHEDULER_ENABLED"]:
        print(
            "Scheduler is disabled. "
            "Set SCHEDULER_ENABLED=true in .env"
        )
        return

    scheduler = create_scheduler(app)

    print("Background scraping scheduler started.")
    print(
        "Refresh interval:",
        app.config["SCRAPE_REFRESH_INTERVAL_HOURS"],
        "hours"
    )
    print(
        "Configured queries:",
        app.config["SCRAPE_SEARCH_QUERIES"]
    )

    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        print("Stopping background scraping scheduler.")
        scheduler.shutdown(wait=True)


if __name__ == "__main__":
    main()
