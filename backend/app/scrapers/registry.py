from app.scrapers.vijay_sales import VijaySalesScraper
from app.scrapers.reliance_digital import RelianceDigitalScraper
from app.scrapers.poorvika import PoorvikaScraper
from app.scrapers.ss_mobile import SSMobileScraper

SCRAPER_REGISTRY = {
    "vijay_sales": VijaySalesScraper,
    "reliance_digital": RelianceDigitalScraper,
    "poorvika": PoorvikaScraper,
    "ss_mobile": SSMobileScraper,
}
