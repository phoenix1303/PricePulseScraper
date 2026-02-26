from datetime import datetime, timezone

from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

from app import db, login_manager


class User(UserMixin, db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    watchlist = db.relationship('Watchlist', backref='user', lazy='dynamic',
                                cascade='all, delete-orphan')
    notifications = db.relationship('Notification', backref='user', lazy='dynamic',
                                    cascade='all, delete-orphan')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


class Bottle(db.Model):
    __tablename__ = 'bottles'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(300), nullable=False, index=True)
    distillery = db.Column(db.String(200), index=True)
    region = db.Column(db.String(100))
    bottle_type = db.Column(db.String(100))
    age_statement = db.Column(db.String(50))
    description = db.Column(db.Text)
    image_url = db.Column(db.String(500))
    source = db.Column(db.String(100), nullable=False)
    source_url = db.Column(db.String(500))
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    sales = db.relationship('Sale', backref='bottle', lazy='dynamic',
                            cascade='all, delete-orphan')
    watchlist_entries = db.relationship('Watchlist', backref='bottle', lazy='dynamic',
                                       cascade='all, delete-orphan')


class Sale(db.Model):
    __tablename__ = 'sales'

    id = db.Column(db.Integer, primary_key=True)
    bottle_id = db.Column(db.Integer, db.ForeignKey('bottles.id'), nullable=False, index=True)
    sale_price = db.Column(db.Float, nullable=False)
    sale_date = db.Column(db.DateTime, nullable=False, index=True)
    auction_house = db.Column(db.String(100), nullable=False)
    auction_url = db.Column(db.String(500))
    lot_number = db.Column(db.String(50))
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        db.UniqueConstraint('bottle_id', 'sale_date', 'auction_house', 'lot_number',
                            name='uq_sale_record'),
    )


class Watchlist(db.Model):
    __tablename__ = 'watchlist'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    bottle_id = db.Column(db.Integer, db.ForeignKey('bottles.id'), nullable=False, index=True)
    added_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        db.UniqueConstraint('user_id', 'bottle_id', name='uq_user_bottle_watch'),
    )


class Notification(db.Model):
    __tablename__ = 'notifications'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    bottle_id = db.Column(db.Integer, db.ForeignKey('bottles.id'), nullable=False)
    message = db.Column(db.Text, nullable=False)
    is_read = db.Column(db.Boolean, default=False)
    auction_url = db.Column(db.String(500))
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    bottle = db.relationship('Bottle')


class ActiveListing(db.Model):
    """Tracks bottles currently listed for auction (not yet sold)."""
    __tablename__ = 'active_listings'

    id = db.Column(db.Integer, primary_key=True)
    bottle_id = db.Column(db.Integer, db.ForeignKey('bottles.id'), nullable=False, index=True)
    auction_house = db.Column(db.String(100), nullable=False)
    auction_url = db.Column(db.String(500))
    current_bid = db.Column(db.Float)
    auction_end_date = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    bottle = db.relationship('Bottle')
