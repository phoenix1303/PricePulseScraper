"""
Base scraper interface.

To add a new auction house:
1. Create a new file in app/scrapers/ (e.g., sothebys.py)
2. Subclass BaseScraper and implement all abstract methods
3. Register it in app/scrapers/__init__.py SCRAPER_REGISTRY
"""

from abc import ABC, abstractmethod


class BaseScraper(ABC):
    """Abstract base class for auction house scrapers."""

    @property
    @abstractmethod
    def name(self):
        """Human-readable name of the auction house."""
        ...

    @property
    @abstractmethod
    def base_url(self):
        """Base URL of the auction house website."""
        ...

    @abstractmethod
    def scrape_past_sales(self, max_pages=None):
        """
        Scrape completed auction results.

        Yields dicts with keys:
            - name (str): Full bottle name
            - distillery (str|None): Distillery name
            - region (str|None): Whisky region
            - bottle_type (str|None): e.g. Single Malt, Blend
            - age_statement (str|None): e.g. "18 Year Old"
            - description (str|None): Longer description
            - image_url (str|None): URL to bottle image
            - source_url (str|None): URL to the original listing
            - sale_price (float): Hammer price
            - sale_date (datetime): When the sale occurred
            - lot_number (str|None): Auction lot number
            - auction_url (str|None): URL to the specific auction
        """
        ...

    @abstractmethod
    def scrape_active_listings(self):
        """
        Scrape currently active auction listings.

        Yields dicts with keys:
            - name (str): Full bottle name
            - distillery (str|None): Distillery name
            - image_url (str|None): URL to bottle image
            - source_url (str|None): URL to the original listing
            - current_bid (float|None): Current bid amount
            - auction_end_date (datetime|None): When auction ends
            - auction_url (str|None): URL to the auction
        """
        ...
