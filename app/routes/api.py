from flask import Blueprint, jsonify, request
from flask_login import login_required, current_user

from app import db
from app.models import Bottle, Sale, Watchlist, Notification

bp = Blueprint('api', __name__, url_prefix='/api')


@bp.route('/search')
@login_required
def search():
    q = request.args.get('q', '').strip()
    if not q or len(q) < 2:
        return jsonify([])

    bottles = (
        Bottle.query
        .filter(Bottle.name.ilike(f'%{q}%'))
        .order_by(Bottle.name)
        .limit(30)
        .all()
    )

    results = []
    for b in bottles:
        latest_sale = (
            Sale.query
            .filter_by(bottle_id=b.id)
            .order_by(Sale.sale_date.desc())
            .first()
        )
        results.append({
            'id': b.id,
            'name': b.name,
            'distillery': b.distillery,
            'image_url': b.image_url,
            'latest_price': latest_sale.sale_price if latest_sale else None,
            'latest_date': latest_sale.sale_date.isoformat() if latest_sale else None,
        })

    return jsonify(results)


@bp.route('/bottle/<int:bottle_id>/sales')
@login_required
def bottle_sales(bottle_id):
    bottle = db.session.get(Bottle, bottle_id)
    if bottle is None:
        return jsonify({'error': 'Bottle not found'}), 404

    sales = (
        Sale.query
        .filter_by(bottle_id=bottle_id)
        .order_by(Sale.sale_date.asc())
        .all()
    )

    return jsonify({
        'bottle': {
            'id': bottle.id,
            'name': bottle.name,
            'distillery': bottle.distillery,
            'image_url': bottle.image_url,
            'description': bottle.description,
        },
        'sales': [
            {
                'price': s.sale_price,
                'date': s.sale_date.isoformat(),
                'auction_house': s.auction_house,
                'auction_url': s.auction_url,
            }
            for s in sales
        ],
    })


@bp.route('/watchlist', methods=['POST'])
@login_required
def add_to_watchlist():
    data = request.get_json(silent=True) or {}
    bottle_id = data.get('bottle_id')
    if not bottle_id:
        return jsonify({'error': 'bottle_id required'}), 400

    bottle = db.session.get(Bottle, bottle_id)
    if bottle is None:
        return jsonify({'error': 'Bottle not found'}), 404

    existing = Watchlist.query.filter_by(
        user_id=current_user.id, bottle_id=bottle_id
    ).first()
    if existing:
        return jsonify({'status': 'already_watching'})

    watch = Watchlist(user_id=current_user.id, bottle_id=bottle_id)
    db.session.add(watch)
    db.session.commit()
    return jsonify({'status': 'added'})


@bp.route('/watchlist/<int:bottle_id>', methods=['DELETE'])
@login_required
def remove_from_watchlist(bottle_id):
    entry = Watchlist.query.filter_by(
        user_id=current_user.id, bottle_id=bottle_id
    ).first()
    if entry:
        db.session.delete(entry)
        db.session.commit()
    return jsonify({'status': 'removed'})


@bp.route('/notifications')
@login_required
def get_notifications():
    notifs = (
        Notification.query
        .filter_by(user_id=current_user.id)
        .order_by(Notification.created_at.desc())
        .limit(20)
        .all()
    )
    return jsonify([
        {
            'id': n.id,
            'message': n.message,
            'is_read': n.is_read,
            'auction_url': n.auction_url,
            'created_at': n.created_at.isoformat(),
        }
        for n in notifs
    ])


@bp.route('/notifications/read', methods=['POST'])
@login_required
def mark_notifications_read():
    Notification.query.filter_by(
        user_id=current_user.id, is_read=False
    ).update({'is_read': True})
    db.session.commit()
    return jsonify({'status': 'ok'})
