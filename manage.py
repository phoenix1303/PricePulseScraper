#!/usr/bin/env python3
"""
CLI management commands for PricePulse.

Usage:
    python manage.py scrape           - Run all scrapers (past sales + active listings)
    python manage.py scrape-sales     - Scrape past sales only
    python manage.py scrape-active    - Scrape active listings only
    python manage.py seed             - Seed the database with sample data for development
"""

import sys

from app import create_app, db
from app.scraper_service import run_past_sales_scrape, run_active_listings_scrape


def cmd_scrape():
    app = create_app()
    with app.app_context():
        print("Scraping past sales...")
        n = run_past_sales_scrape()
        print(f"  -> {n} new sales added")
        print("Scraping active listings...")
        m = run_active_listings_scrape()
        print(f"  -> {m} new notifications generated")


def cmd_scrape_sales():
    app = create_app()
    with app.app_context():
        n = run_past_sales_scrape()
        print(f"{n} new sales added")


def cmd_scrape_active():
    app = create_app()
    with app.app_context():
        m = run_active_listings_scrape()
        print(f"{m} new notifications generated")


def cmd_seed():
    """Insert sample data for development and demonstration."""
    from datetime import datetime, timezone, timedelta
    import random

    app = create_app()
    with app.app_context():
        from app.models import Bottle, Sale

        if Bottle.query.count() > 0:
            print("Database already has data. Skipping seed.")
            return

        sample_bottles = [
            {
                'name': 'Macallan 18 Year Old Sherry Oak 2023 Release',
                'distillery': 'Macallan',
                'region': 'Speyside',
                'bottle_type': 'Single Malt',
                'age_statement': '18 Year Old',
                'description': 'The Macallan 18 Year Old Sherry Oak is matured exclusively in hand-picked sherry seasoned oak casks from Jerez, Spain. Rich dried fruits, spice and chocolate orange.',
                'image_url': None,
                'source': 'Unicorn Auctions',
            },
            {
                'name': 'Yamazaki 18 Year Old',
                'distillery': 'Yamazaki',
                'region': 'Japan',
                'bottle_type': 'Single Malt',
                'age_statement': '18 Year Old',
                'description': 'Suntory Yamazaki 18 is a prestigious Japanese single malt with complex layers of dried fruit, dark chocolate, and Mizunara oak spice.',
                'image_url': None,
                'source': 'Unicorn Auctions',
            },
            {
                'name': 'Pappy Van Winkle Family Reserve 15 Year Old',
                'distillery': 'Pappy Van Winkle',
                'region': 'Kentucky',
                'bottle_type': 'Bourbon',
                'age_statement': '15 Year Old',
                'description': 'One of the most sought-after bourbons in the world. Rich caramel, vanilla, and oak with a long, warm finish.',
                'image_url': None,
                'source': 'Unicorn Auctions',
            },
            {
                'name': 'Ardbeg Uigeadail',
                'distillery': 'Ardbeg',
                'region': 'Islay',
                'bottle_type': 'Single Malt',
                'age_statement': None,
                'description': 'A marriage of deep smoky Ardbeg with luscious sweet sherry cask whisky. Intense and powerful with peat smoke, espresso, and dark chocolate.',
                'image_url': None,
                'source': 'Unicorn Auctions',
            },
            {
                'name': 'Highland Park 25 Year Old',
                'distillery': 'Highland Park',
                'region': 'Islands',
                'bottle_type': 'Single Malt',
                'age_statement': '25 Year Old',
                'description': 'A deeply satisfying single malt with notes of honey, peat smoke, dried fruits, and dark chocolate. Matured in sherry-seasoned European and American oak casks.',
                'image_url': None,
                'source': 'Unicorn Auctions',
            },
            {
                'name': 'Lagavulin 16 Year Old',
                'distillery': 'Lagavulin',
                'region': 'Islay',
                'bottle_type': 'Single Malt',
                'age_statement': '16 Year Old',
                'description': 'The definitive Islay malt. Dry peat smoke with iodine and seaweed, followed by sweet rich fruit and a long smoky finish.',
                'image_url': None,
                'source': 'Unicorn Auctions',
            },
            {
                'name': 'Buffalo Trace Antique Collection George T. Stagg 2023',
                'distillery': 'George T. Stagg',
                'region': 'Kentucky',
                'bottle_type': 'Bourbon',
                'age_statement': None,
                'description': 'An uncut, unfiltered bourbon from the Buffalo Trace Antique Collection. Bold and complex with dark chocolate, espresso, and tobacco.',
                'image_url': None,
                'source': 'Unicorn Auctions',
            },
            {
                'name': 'Hibiki 21 Year Old',
                'distillery': 'Hibiki',
                'region': 'Japan',
                'bottle_type': 'Blend',
                'age_statement': '21 Year Old',
                'description': 'A harmonious blend of malt and grain whiskies aged at least 21 years. Sandalwood, dried fruits, and Mizunara oak notes.',
                'image_url': None,
                'source': 'Unicorn Auctions',
            },
            {
                'name': 'GlenDronach 21 Year Old Parliament',
                'distillery': 'GlenDronach',
                'region': 'Highland',
                'bottle_type': 'Single Malt',
                'age_statement': '21 Year Old',
                'description': 'Matured for a minimum of 21 years in a combination of Oloroso and Pedro Ximenez sherry casks. Rich dark fruit, coffee, and bitter chocolate.',
                'image_url': None,
                'source': 'Unicorn Auctions',
            },
            {
                'name': 'Springbank 15 Year Old',
                'distillery': 'Springbank',
                'region': 'Campbeltown',
                'bottle_type': 'Single Malt',
                'age_statement': '15 Year Old',
                'description': 'Triple distilled and matured in a mix of sherry and bourbon casks. Complex and characterful with maritime notes, dried fruit, and gentle peat.',
                'image_url': None,
                'source': 'Unicorn Auctions',
            },
        ]

        now = datetime.now(timezone.utc)
        base_prices = [350, 600, 1200, 80, 450, 90, 800, 950, 120, 180]

        for i, data in enumerate(sample_bottles):
            bottle = Bottle(**data)
            db.session.add(bottle)
            db.session.flush()

            base = base_prices[i]
            # Generate ~20 sale records over the past 5 years
            for j in range(random.randint(12, 25)):
                days_ago = random.randint(1, 365 * 5)
                sale_date = now - timedelta(days=days_ago)
                # Price varies +/- 30% with an upward trend
                trend = 1 + (365 * 5 - days_ago) / (365 * 5) * 0.3
                price = round(base * trend * random.uniform(0.8, 1.2), 2)
                sale = Sale(
                    bottle_id=bottle.id,
                    sale_price=price,
                    sale_date=sale_date,
                    auction_house='Unicorn Auctions',
                    lot_number=f'SEED-{bottle.id}-{j}',
                )
                db.session.add(sale)

        db.session.commit()
        print(f"Seeded {len(sample_bottles)} bottles with sample sale history.")


if __name__ == '__main__':
    commands = {
        'scrape': cmd_scrape,
        'scrape-sales': cmd_scrape_sales,
        'scrape-active': cmd_scrape_active,
        'seed': cmd_seed,
    }

    if len(sys.argv) < 2 or sys.argv[1] not in commands:
        print(__doc__)
        sys.exit(1)

    commands[sys.argv[1]]()
