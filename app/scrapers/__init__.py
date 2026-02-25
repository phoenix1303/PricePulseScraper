from app.scrapers.base import BaseScraper
from app.scrapers.unicorn import UnicornAuctionsScraper

# Registry of all available scrapers. Add new auction house scrapers here.
SCRAPER_REGISTRY = {
    'unicorn': UnicornAuctionsScraper,
}


def get_all_scrapers():
    """Return instances of all registered scrapers."""
    return {name: cls() for name, cls in SCRAPER_REGISTRY.items()}


def get_scraper(name):
    """Return a single scraper instance by name."""
    cls = SCRAPER_REGISTRY.get(name)
    if cls is None:
        raise ValueError(f"Unknown scraper: {name}. Available: {list(SCRAPER_REGISTRY.keys())}")
    return cls()
