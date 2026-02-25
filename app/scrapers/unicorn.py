"""
Scraper for Unicorn Auctions (https://www.unicornauctions.com/).

Unicorn Auctions is a Next.js / React SPA that loads auction data
client-side.  The scraper attempts several strategies:

1. Hit known API endpoints under /api/ for JSON data.
2. Parse server-rendered HTML / embedded __NEXT_DATA__ JSON blobs.
3. Fall back to HTML scraping of rendered lot pages.

If the site structure changes, update the constants and parsing logic below.
"""

import logging
import re
import time
from datetime import datetime, timezone

import requests
from bs4 import BeautifulSoup

from app.scrapers.base import BaseScraper

logger = logging.getLogger(__name__)

# Rate-limit between requests (seconds)
REQUEST_DELAY = 1.5
HEADERS = {
    'User-Agent': (
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
        '(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    ),
    'Accept': 'text/html,application/xhtml+xml,application/json',
}


class UnicornAuctionsScraper(BaseScraper):

    @property
    def name(self):
        return 'Unicorn Auctions'

    @property
    def base_url(self):
        return 'https://www.unicornauctions.com'

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _session(self):
        s = requests.Session()
        s.headers.update(HEADERS)
        return s

    def _get(self, session, url, retries=3):
        """GET with retries and polite delay."""
        for attempt in range(retries):
            try:
                time.sleep(REQUEST_DELAY)
                resp = session.get(url, timeout=30)
                resp.raise_for_status()
                return resp
            except requests.RequestException as exc:
                logger.warning("Request failed (attempt %d/%d): %s – %s",
                               attempt + 1, retries, url, exc)
                if attempt < retries - 1:
                    time.sleep(2 ** attempt)
        return None

    def _extract_next_data(self, html):
        """Extract __NEXT_DATA__ JSON from a Next.js page."""
        import json
        match = re.search(
            r'<script\s+id="__NEXT_DATA__"\s+type="application/json">(.*?)</script>',
            html, re.DOTALL,
        )
        if match:
            try:
                return json.loads(match.group(1))
            except json.JSONDecodeError:
                pass
        return None

    def _parse_price(self, text):
        """Extract a numeric price from a string like '$1,234' or '£950'."""
        if not text:
            return None
        cleaned = re.sub(r'[^\d.]', '', str(text))
        try:
            return float(cleaned)
        except (ValueError, TypeError):
            return None

    def _parse_date(self, text):
        """Try several common date formats."""
        if not text:
            return None
        text = text.strip()
        for fmt in (
            '%Y-%m-%dT%H:%M:%S.%fZ',
            '%Y-%m-%dT%H:%M:%SZ',
            '%Y-%m-%d',
            '%B %d, %Y',
            '%b %d, %Y',
            '%m/%d/%Y',
            '%d/%m/%Y',
        ):
            try:
                return datetime.strptime(text, fmt).replace(tzinfo=timezone.utc)
            except ValueError:
                continue
        return None

    def _extract_distillery(self, name):
        """Best-effort distillery extraction from bottle name."""
        if not name:
            return None
        # Common distillery names often appear as the first words
        known = [
            'Macallan', 'Yamazaki', 'Hibiki', 'Glenfiddich', 'Glenlivet',
            'Ardbeg', 'Lagavulin', 'Laphroaig', 'Bowmore', 'Highland Park',
            'Springbank', 'Balvenie', 'Dalmore', 'GlenDronach', 'Talisker',
            'Caol Ila', 'Bunnahabhain', 'Bruichladdich', 'Oban', 'Aberlour',
            'Glenmorangie', 'Nikka', 'Suntory', 'Karuizawa', 'Chichibu',
            'Hanyu', 'Buffalo Trace', 'Pappy Van Winkle', 'Wild Turkey',
            'Four Roses', 'Maker\'s Mark', 'Woodford Reserve', 'Blanton',
            'Eagle Rare', 'Weller', 'Elijah Craig', 'Booker', 'Knob Creek',
            'Jim Beam', 'Jack Daniel', 'George T. Stagg', 'Sazerac',
            'Redbreast', 'Midleton', 'Jameson', 'Bushmills',
        ]
        name_lower = name.lower()
        for d in known:
            if d.lower() in name_lower:
                return d
        return None

    def _extract_age(self, name):
        """Extract age statement like '18 Year Old' from name."""
        if not name:
            return None
        match = re.search(r'(\d{1,2})\s*[-]?\s*[Yy](?:ear|r)?s?\s*[Oo]ld', name)
        if match:
            return f"{match.group(1)} Year Old"
        return None

    # ------------------------------------------------------------------
    # Strategy 1: Attempt API-based scraping
    # ------------------------------------------------------------------

    def _try_api_ended_auctions(self, session, max_pages=None):
        """Try fetching ended auctions via potential API routes."""
        import json

        results = []
        api_patterns = [
            f'{self.base_url}/api/lots?status=ended&page={{page}}&limit=50',
            f'{self.base_url}/api/auctions/ended?page={{page}}&limit=50',
            f'{self.base_url}/api/v1/lots?ended=true&page={{page}}&limit=50',
        ]

        for pattern in api_patterns:
            page = 1
            while True:
                if max_pages and page > max_pages:
                    break
                url = pattern.format(page=page)
                resp = self._get(session, url)
                if resp is None or resp.status_code != 200:
                    break
                try:
                    data = resp.json()
                except (json.JSONDecodeError, ValueError):
                    break

                items = []
                if isinstance(data, list):
                    items = data
                elif isinstance(data, dict):
                    items = data.get('lots', data.get('items', data.get('results', [])))

                if not items:
                    break

                for item in items:
                    result = self._normalize_api_item(item)
                    if result:
                        results.append(result)

                page += 1

            if results:
                return results

        return results

    def _normalize_api_item(self, item):
        """Normalize an API JSON item into our standard dict format."""
        if not isinstance(item, dict):
            return None

        name = (item.get('title') or item.get('name') or
                item.get('lotTitle') or item.get('lot_title', ''))
        if not name:
            return None

        price = (item.get('hammerPrice') or item.get('hammer_price') or
                 item.get('salePrice') or item.get('sale_price') or
                 item.get('price') or item.get('winningBid') or
                 item.get('winning_bid'))
        price = self._parse_price(price)
        if not price:
            return None

        date_str = (item.get('endDate') or item.get('end_date') or
                    item.get('saleDate') or item.get('sale_date') or
                    item.get('closedAt') or item.get('closed_at'))
        sale_date = self._parse_date(str(date_str)) if date_str else None
        if not sale_date:
            return None

        image = (item.get('imageUrl') or item.get('image_url') or
                 item.get('image') or item.get('thumbnail'))
        if image and not image.startswith('http'):
            image = f"{self.base_url}{image}"

        lot_url = item.get('url') or item.get('lotUrl') or item.get('lot_url')
        if lot_url and not lot_url.startswith('http'):
            lot_url = f"{self.base_url}{lot_url}"

        return {
            'name': name.strip(),
            'distillery': self._extract_distillery(name),
            'region': None,
            'bottle_type': item.get('category') or item.get('type'),
            'age_statement': self._extract_age(name),
            'description': item.get('description', ''),
            'image_url': image,
            'source_url': lot_url,
            'sale_price': price,
            'sale_date': sale_date,
            'lot_number': str(item.get('lotNumber', item.get('lot_number', ''))),
            'auction_url': lot_url,
        }

    # ------------------------------------------------------------------
    # Strategy 2: HTML / __NEXT_DATA__ scraping
    # ------------------------------------------------------------------

    def _scrape_ended_html(self, session, max_pages=None):
        """Scrape ended auctions by navigating HTML pages."""
        results = []
        page_paths = [
            '/auctions/ended',
            '/ended-auctions',
            '/past-auctions',
            '/auctions?status=ended',
        ]

        for path in page_paths:
            url = f'{self.base_url}{path}'
            resp = self._get(session, url)
            if resp is None or resp.status_code != 200:
                continue

            # Try __NEXT_DATA__ first
            next_data = self._extract_next_data(resp.text)
            if next_data:
                items = self._extract_lots_from_next_data(next_data)
                results.extend(items)
                if results:
                    return results

            # Fall back to HTML parsing
            soup = BeautifulSoup(resp.text, 'lxml')
            items = self._parse_lot_cards(soup)
            results.extend(items)
            if results:
                break

        return results

    def _extract_lots_from_next_data(self, data):
        """Recursively search __NEXT_DATA__ for lot/auction items."""
        results = []

        def _walk(obj):
            if isinstance(obj, dict):
                # Check if this dict looks like a lot
                if ('title' in obj or 'name' in obj) and any(
                    k in obj for k in ('hammerPrice', 'hammer_price', 'salePrice',
                                       'price', 'winningBid')
                ):
                    item = self._normalize_api_item(obj)
                    if item:
                        results.append(item)
                for v in obj.values():
                    _walk(v)
            elif isinstance(obj, list):
                for v in obj:
                    _walk(v)

        _walk(data)
        return results

    def _parse_lot_cards(self, soup):
        """Parse lot cards from rendered HTML."""
        results = []

        # Common card selectors
        selectors = [
            'div.lot-card', 'div.auction-lot', 'article.lot',
            'div[class*="lot"]', 'div[class*="Lot"]',
            'a[href*="/lot/"]', 'a[href*="/lots/"]',
        ]

        cards = []
        for sel in selectors:
            cards = soup.select(sel)
            if cards:
                break

        for card in cards:
            try:
                # Name
                name_el = (card.select_one('h2, h3, h4, [class*="title"], [class*="name"]'))
                name = name_el.get_text(strip=True) if name_el else ''
                if not name:
                    continue

                # Price
                price_el = card.select_one(
                    '[class*="price"], [class*="Price"], [class*="hammer"], '
                    '[class*="bid"], [class*="result"]'
                )
                price = self._parse_price(price_el.get_text() if price_el else '')
                if not price:
                    continue

                # Date
                date_el = card.select_one(
                    '[class*="date"], [class*="Date"], time'
                )
                date_text = (date_el.get('datetime') or date_el.get_text(strip=True)
                             if date_el else '')
                sale_date = self._parse_date(date_text)

                # Image
                img_el = card.select_one('img')
                image_url = None
                if img_el:
                    image_url = img_el.get('src') or img_el.get('data-src')
                    if image_url and not image_url.startswith('http'):
                        image_url = f"{self.base_url}{image_url}"

                # Link
                link_el = card if card.name == 'a' else card.select_one('a')
                lot_url = None
                if link_el and link_el.get('href'):
                    lot_url = link_el['href']
                    if not lot_url.startswith('http'):
                        lot_url = f"{self.base_url}{lot_url}"

                results.append({
                    'name': name,
                    'distillery': self._extract_distillery(name),
                    'region': None,
                    'bottle_type': None,
                    'age_statement': self._extract_age(name),
                    'description': '',
                    'image_url': image_url,
                    'source_url': lot_url,
                    'sale_price': price,
                    'sale_date': sale_date,
                    'lot_number': '',
                    'auction_url': lot_url,
                })
            except Exception as exc:
                logger.debug("Failed to parse lot card: %s", exc)
                continue

        return results

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def scrape_past_sales(self, max_pages=None):
        session = self._session()

        # Strategy 1: API
        logger.info("Trying API-based scraping for ended auctions...")
        results = self._try_api_ended_auctions(session, max_pages=max_pages)

        # Strategy 2: HTML
        if not results:
            logger.info("API scraping returned nothing, trying HTML scraping...")
            results = self._scrape_ended_html(session, max_pages=max_pages)

        logger.info("Scraped %d past sale records from Unicorn Auctions", len(results))
        yield from results

    def scrape_active_listings(self):
        session = self._session()

        # Try API first
        import json
        api_urls = [
            f'{self.base_url}/api/lots?status=active&limit=100',
            f'{self.base_url}/api/auctions/current?limit=100',
        ]

        for url in api_urls:
            resp = self._get(session, url)
            if resp and resp.status_code == 200:
                try:
                    data = resp.json()
                    items = data if isinstance(data, list) else data.get('lots', [])
                    for item in items:
                        yield self._normalize_active_item(item)
                    return
                except (json.JSONDecodeError, ValueError):
                    continue

        # Fall back to HTML
        for path in ['/auctions', '/auctions/current', '/']:
            resp = self._get(session, f'{self.base_url}{path}')
            if resp and resp.status_code == 200:
                next_data = self._extract_next_data(resp.text)
                if next_data:
                    yield from self._extract_active_from_next_data(next_data)
                    return

                soup = BeautifulSoup(resp.text, 'lxml')
                yield from self._parse_active_lot_cards(soup)
                return

    def _normalize_active_item(self, item):
        if not isinstance(item, dict):
            return None
        name = item.get('title') or item.get('name') or ''
        if not name:
            return None
        image = item.get('imageUrl') or item.get('image_url') or item.get('image')
        if image and not image.startswith('http'):
            image = f"{self.base_url}{image}"
        lot_url = item.get('url') or item.get('lotUrl')
        if lot_url and not lot_url.startswith('http'):
            lot_url = f"{self.base_url}{lot_url}"
        end_date = self._parse_date(
            str(item.get('endDate') or item.get('end_date') or '')
        )
        return {
            'name': name.strip(),
            'distillery': self._extract_distillery(name),
            'image_url': image,
            'source_url': lot_url,
            'current_bid': self._parse_price(
                item.get('currentBid') or item.get('current_bid') or item.get('bid')
            ),
            'auction_end_date': end_date,
            'auction_url': lot_url,
        }

    def _extract_active_from_next_data(self, data):
        results = []

        def _walk(obj):
            if isinstance(obj, dict):
                if ('title' in obj or 'name' in obj) and any(
                    k in obj for k in ('currentBid', 'current_bid', 'bid', 'startingBid')
                ):
                    item = self._normalize_active_item(obj)
                    if item:
                        results.append(item)
                for v in obj.values():
                    _walk(v)
            elif isinstance(obj, list):
                for v in obj:
                    _walk(v)

        _walk(data)
        return results

    def _parse_active_lot_cards(self, soup):
        selectors = [
            'div.lot-card', 'div.auction-lot', 'article.lot',
            'div[class*="lot"]', 'a[href*="/lot/"]',
        ]
        cards = []
        for sel in selectors:
            cards = soup.select(sel)
            if cards:
                break

        for card in cards:
            try:
                name_el = card.select_one('h2, h3, h4, [class*="title"], [class*="name"]')
                name = name_el.get_text(strip=True) if name_el else ''
                if not name:
                    continue

                img_el = card.select_one('img')
                image_url = None
                if img_el:
                    image_url = img_el.get('src') or img_el.get('data-src')
                    if image_url and not image_url.startswith('http'):
                        image_url = f"{self.base_url}{image_url}"

                link_el = card if card.name == 'a' else card.select_one('a')
                lot_url = None
                if link_el and link_el.get('href'):
                    lot_url = link_el['href']
                    if not lot_url.startswith('http'):
                        lot_url = f"{self.base_url}{lot_url}"

                bid_el = card.select_one('[class*="bid"], [class*="price"]')
                bid = self._parse_price(bid_el.get_text() if bid_el else '')

                yield {
                    'name': name,
                    'distillery': self._extract_distillery(name),
                    'image_url': image_url,
                    'source_url': lot_url,
                    'current_bid': bid,
                    'auction_end_date': None,
                    'auction_url': lot_url,
                }
            except Exception as exc:
                logger.debug("Failed to parse active lot card: %s", exc)
                continue
