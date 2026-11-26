
import os
from dotenv import load_dotenv

load_dotenv()


class Config:

    # EMI calculation assumptions
    EMI_DEFAULT_ANNUAL_INTEREST_RATE = float(
        os.getenv("EMI_DEFAULT_ANNUAL_INTEREST_RATE", "15")
    )

    EMI_DEFAULT_TENURES = tuple(
        int(value.strip())
        for value in os.getenv(
            "EMI_DEFAULT_TENURES",
            "3,6,9,12,18,24"
        ).split(",")
        if value.strip()
    )
    
    # Background scheduler
    SCHEDULER_ENABLED = (
        os.getenv("SCHEDULER_ENABLED", "false").lower() == "true"
    )

    SCHEDULER_TIMEZONE = os.getenv(
        "SCHEDULER_TIMEZONE",
        "Asia/Kolkata"
    )

    SCRAPE_REFRESH_INTERVAL_HOURS = int(
        os.getenv("SCRAPE_REFRESH_INTERVAL_HOURS", "6")
    )

    SCRAPE_SEARCH_QUERIES = [
        query.strip()
        for query in os.getenv(
            "SCRAPE_SEARCH_QUERIES",
            "OPPO Reno16c,Vivo T5x,Samsung Galaxy S series"
        ).split(",")
        if query.strip()
    ]

    SECRET_KEY = os.getenv("SECRET_KEY")

    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL")

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
    }

    FRONTEND_URL = os.getenv(
        "FRONTEND_URL",
        "http://localhost:5173"
    )
