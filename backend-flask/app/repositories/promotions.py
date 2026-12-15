from sqlalchemy import and_

from ..extensions import db
from ..models.promotion import Promotion


def list_promotions(search, discount_type, is_active, is_current, current_at, offset, limit, sort_by, sort_order):
    query = Promotion.query
    if search:
        query = query.filter(Promotion.name.ilike(search, escape="\\"))
    if discount_type:
        query = query.filter_by(discount_type=discount_type)
    if is_active is not None:
        query = query.filter_by(is_active=is_active)
    if is_current is not None:
        validity = and_(Promotion.is_active.is_(True), Promotion.starts_at <= current_at, Promotion.ends_at > current_at)
        query = query.filter(validity if is_current else ~validity)
    total = query.count()
    column = {"name": Promotion.name, "starts_at": Promotion.starts_at, "ends_at": Promotion.ends_at}[sort_by]
    if sort_order == "desc":
        query = query.order_by(column.desc(), Promotion.id.desc())
    else:
        query = query.order_by(column, Promotion.id)
    return query.offset(offset).limit(limit).all(), total


def get_promotion(promotion_id):
    return db.session.get(Promotion, promotion_id)


def create_promotion(values, user_id):
    promotion = Promotion(**values, created_by_id=user_id)
    db.session.add(promotion)
    db.session.commit()
    return promotion


def save_promotion(promotion):
    db.session.commit()
    return promotion
