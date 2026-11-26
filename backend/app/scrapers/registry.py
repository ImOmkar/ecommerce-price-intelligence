from app.scrapers.vijay_sales import VijaySalesScraper
from app.scrapers.reliance_digital import RelianceDigitalScraper
from app.scrapers.poorvika import PoorvikaScraper


SCRAPER_REGISTRY = {
    "vijay_sales": VijaySalesScraper,
    "reliance_digital": RelianceDigitalScraper,
    "poorvika": PoorvikaScraper,
}
