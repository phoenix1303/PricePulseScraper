from flask import Blueprint, render_template
from flask_login import login_required, current_user

from app import db
from app.models import Bottle, Watchlist, Notification

bp = Blueprint('main', __name__)


@bp.route('/dashboard')
@login_required
def dashboard():
    watchlist_items = (
        db.session.query(Watchlist, Bottle)
        .join(Bottle, Watchlist.bottle_id == Bottle.id)
        .filter(Watchlist.user_id == current_user.id)
        .order_by(Watchlist.added_at.desc())
        .all()
    )
    unread_count = Notification.query.filter_by(
        user_id=current_user.id, is_read=False
    ).count()
    return render_template('dashboard.html',
                           watchlist_items=watchlist_items,
                           unread_count=unread_count)


@bp.route('/bottle/<int:bottle_id>')
@login_required
def bottle_detail(bottle_id):
    bottle = db.session.get(Bottle, bottle_id)
    if bottle is None:
        return render_template('404.html'), 404

    is_watched = Watchlist.query.filter_by(
        user_id=current_user.id, bottle_id=bottle_id
    ).first() is not None

    return render_template('bottle_detail.html', bottle=bottle, is_watched=is_watched)


@bp.route('/profile')
@login_required
def profile():
    return render_template('profile.html')


@bp.route('/notifications')
@login_required
def notifications():
    notifs = (
        Notification.query
        .filter_by(user_id=current_user.id)
        .order_by(Notification.created_at.desc())
        .limit(50)
        .all()
    )
    # Mark as read
    Notification.query.filter_by(
        user_id=current_user.id, is_read=False
    ).update({'is_read': True})
    db.session.commit()
    return render_template('notifications.html', notifications=notifs)
