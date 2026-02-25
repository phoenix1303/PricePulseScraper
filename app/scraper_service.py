"""
Service layer that runs scrapers and persists results to the database.
"""

import logging
from datetime import datetime, timezone

from app import db
from app.models import Bottle, Sale, ActiveListing, Notification, Watchlist
from app.scrapers import get_all_scrapers

logger = logging.getLogger(__name__)


def _find_or_create_bottle(data, source_name):
    """Find an existing bottle by name + source, or create a new one."""
    bottle = Bottle.query.filter(
        db.func.lower(Bottle.name) == data['name'].lower(),
        Bottle.source == source_name,
    ).first()

    if bottle is None:
        bottle = Bottle(
            name=data['name'],
            distillery=data.get('distillery'),
            region=data.get('region'),
            bottle_type=data.get('bottle_type'),
            age_statement=data.get('age_statement'),
            description=data.get('description', ''),
            image_url=data.get('image_url'),
            source=source_name,
            source_url=data.get('source_url'),
        )
        db.session.add(bottle)
        db.session.flush()
    else:
        # Update image/description if we have better data
        if data.get('image_url') and not bottle.image_url:
            bottle.image_url = data['image_url']
        if data.get('description') and not bottle.description:
            bottle.description = data['description']

    return bottle


def run_past_sales_scrape(scraper_name=None):
    """Scrape past sales from all (or one) auction houses and store them."""
    from app.scrapers import get_all_scrapers, get_scraper

    scrapers = {scraper_name: get_scraper(scraper_name)} if scraper_name else get_all_scrapers()

    total_new = 0
    for name, scraper in scrapers.items():
        logger.info("Scraping past sales from %s ...", scraper.name)
        count = 0
        for data in scraper.scrape_past_sales():
            try:
                bottle = _find_or_create_bottle(data, scraper.name)
                existing = Sale.query.filter_by(
                    bottle_id=bottle.id,
                    sale_date=data['sale_date'],
                    auction_house=scraper.name,
                    lot_number=data.get('lot_number', ''),
                ).first()
                if existing:
                    continue

                sale = Sale(
                    bottle_id=bottle.id,
                    sale_price=data['sale_price'],
                    sale_date=data['sale_date'],
                    auction_house=scraper.name,
                    auction_url=data.get('auction_url'),
                    lot_number=data.get('lot_number', ''),
                )
                db.session.add(sale)
                count += 1
            except Exception as exc:
                logger.warning("Error processing sale record: %s", exc)
                db.session.rollback()
                continue

        db.session.commit()
        logger.info("Added %d new sales from %s", count, scraper.name)
        total_new += count

    return total_new


def run_active_listings_scrape(scraper_name=None):
    """Scrape active listings and generate notifications for watchlisted bottles."""
    from app.scrapers import get_all_scrapers, get_scraper

    scrapers = {scraper_name: get_scraper(scraper_name)} if scraper_name else get_all_scrapers()

    total_new = 0
    for name, scraper in scrapers.items():
        logger.info("Scraping active listings from %s ...", scraper.name)

        # Clear old active listings for this auction house
        ActiveListing.query.filter_by(auction_house=scraper.name).delete()

        for data in scraper.scrape_active_listings():
            if data is None:
                continue
            try:
                bottle = _find_or_create_bottle(data, scraper.name)
                listing = ActiveListing(
                    bottle_id=bottle.id,
                    auction_house=scraper.name,
                    auction_url=data.get('auction_url'),
                    current_bid=data.get('current_bid'),
                    auction_end_date=data.get('auction_end_date'),
                )
                db.session.add(listing)

                # Generate notifications for users watching this bottle
                watchers = Watchlist.query.filter_by(bottle_id=bottle.id).all()
                for watch in watchers:
                    existing = Notification.query.filter_by(
                        user_id=watch.user_id,
                        bottle_id=bottle.id,
                        auction_url=data.get('auction_url'),
                    ).first()
                    if not existing:
                        notif = Notification(
                            user_id=watch.user_id,
                            bottle_id=bottle.id,
                            message=f'"{bottle.name}" is now listed on {scraper.name}!',
                            auction_url=data.get('auction_url'),
                        )
                        db.session.add(notif)
                        total_new += 1

            except Exception as exc:
                logger.warning("Error processing active listing: %s", exc)
                db.session.rollback()
                continue

        db.session.commit()

    logger.info("Generated %d new notifications", total_new)
    return total_new
