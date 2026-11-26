
from unittest.mock import MagicMock

import pytest

import app.scrapers.reliance_digital as scraper_module
from app.scrapers.reliance_digital import RelianceDigitalScraper


@pytest.fixture(autouse=True)
def clear_product_url_cache():
    RelianceDigitalScraper._product_urls_cache.clear()
    yield
    RelianceDigitalScraper._product_urls_cache.clear()


def create_scraper(monkeypatch, sitemap_urls=None, product_urls=None):
    scraper = RelianceDigitalScraper.__new__(RelianceDigitalScraper)

    scraper.session = MagicMock()

    sitemap_urls = sitemap_urls or [
        "https://www.reliancedigital.in/sitemap/products/1/page.sitemap.xml"
    ]

    product_urls = product_urls or [
        "https://www.reliancedigital.in/product/oppo-reno16c/p/123"
    ]

    monkeypatch.setattr(
        scraper,
        "_get_product_sitemap_urls",
        MagicMock(return_value=sitemap_urls),
    )

    sitemap_xml = (
        "<urlset>"
        + "".join(
            f"<url><loc>{url}</loc></url>"
            for url in product_urls
        )
        + "</urlset>"
    )

    response = MagicMock()
    response.content = sitemap_xml.encode("utf-8")
    response.raise_for_status.return_value = None

    scraper.session.get.return_value = response

    return scraper


def test_product_urls_are_reused_across_scraper_instances(monkeypatch):
    monkeypatch.setattr(
        scraper_module,
        "monotonic",
        lambda: 100,
    )

    first_scraper = create_scraper(monkeypatch)

    first_result = first_scraper._get_product_urls()

    assert len(first_result) == 1
    assert first_scraper.session.get.call_count == 1

    second_scraper = create_scraper(monkeypatch)

    second_scraper._get_product_sitemap_urls = MagicMock(
        side_effect=AssertionError(
            "Sitemap discovery should not happen while cache is valid"
        )
    )

    second_result = second_scraper._get_product_urls()

    assert second_result == first_result
    second_scraper.session.get.assert_not_called()
    second_scraper._get_product_sitemap_urls.assert_not_called()


def test_expired_cache_triggers_sitemap_refresh(monkeypatch):
    clock = {"now": 100}

    monkeypatch.setattr(
        scraper_module,
        "monotonic",
        lambda: clock["now"],
    )

    first_scraper = create_scraper(monkeypatch)

    first_result = first_scraper._get_product_urls()

    assert len(first_result) == 1

    clock["now"] = (
        100 + RelianceDigitalScraper.PRODUCT_URL_CACHE_TTL_SECONDS + 1
    )

    second_scraper = create_scraper(
        monkeypatch,
        product_urls=[
            "https://www.reliancedigital.in/product/vivo-t5x/p/456"
        ],
    )

    second_result = second_scraper._get_product_urls()

    assert len(second_result) == 1
    assert "vivo-t5x" in second_result[0]
    assert second_scraper.session.get.call_count == 1


def test_force_refresh_bypasses_valid_cache(monkeypatch):
    monkeypatch.setattr(
        scraper_module,
        "monotonic",
        lambda: 100,
    )

    first_scraper = create_scraper(monkeypatch)
    first_scraper._get_product_urls()

    refreshed_url = (
        "https://www.reliancedigital.in/product/samsung-galaxy-s/p/789"
    )

    second_scraper = create_scraper(
        monkeypatch,
        product_urls=[refreshed_url],
    )

    result = second_scraper._get_product_urls(force_refresh=True)

    assert result == [refreshed_url]
    assert second_scraper.session.get.call_count == 1
