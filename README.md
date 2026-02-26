# PricePulse

Track whisky bottle auction prices, build your watchlist, and get alerts when your bottles go on sale.

## Features

- **Price Tracking** — View historical sale prices for whisky bottles across auction houses
- **Interactive Charts** — Sale price over time with Chart.js graphs
- **Search** — Find any bottle by name or distillery
- **Watchlist** — Save your favorite bottles and track them
- **Notifications** — Get alerted when a watched bottle is listed at auction
- **User Accounts** — Register, log in, manage your profile

## Tech Stack

- **Backend:** Flask, SQLAlchemy, Flask-Login
- **Frontend:** Vanilla HTML/CSS/JS, Chart.js
- **Database:** SQLite (development), easily swappable via `DATABASE_URL`
- **Scraping:** requests + BeautifulSoup with pluggable adapter pattern

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Seed sample data (optional, for development)
python manage.py seed

# Run the app
python run.py
```

Then open http://localhost:5000 in your browser.

## Scraper Architecture

Scrapers are pluggable. Each auction house has its own adapter in `app/scrapers/`.

To add a new auction house:

1. Create a new file in `app/scrapers/` (e.g., `sothebys.py`)
2. Subclass `BaseScraper` and implement `scrape_past_sales()` and `scrape_active_listings()`
3. Register it in `app/scrapers/__init__.py` under `SCRAPER_REGISTRY`

Run scrapers manually:

```bash
python manage.py scrape           # All scrapers
python manage.py scrape-sales     # Past sales only
python manage.py scrape-active    # Active listings only
```

## Project Structure

```
PricePulseScraper/
├── app/
│   ├── __init__.py          # Flask app factory
│   ├── models.py            # SQLAlchemy models
│   ├── scraper_service.py   # Scraper orchestration & DB persistence
│   ├── routes/
│   │   ├── auth.py          # Login / register / logout
│   │   ├── main.py          # Dashboard, bottle detail, profile, notifications
│   │   └── api.py           # JSON API (search, sales data, watchlist)
│   ├── scrapers/
│   │   ├── base.py          # Abstract base scraper
│   │   └── unicorn.py       # Unicorn Auctions adapter
│   ├── templates/           # Jinja2 HTML templates
│   └── static/
│       ├── css/style.css
│       └── js/app.js
├── config.py
├── run.py                   # Flask dev server entry point
├── manage.py                # CLI management commands
└── requirements.txt
```
