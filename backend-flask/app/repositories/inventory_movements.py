from sqlalchemy import case, func
from sqlalchemy.orm import joinedload

from ..extensions import db
from ..models.inventory import Inventory
from ..models.inventory_movement import InventoryMovement
from ..models.product import Product
from ..models.order import OrderItem


def list_movements(product_id, branch_id, movement_type, starts_at, ends_at, offset, limit, sort_by, sort_order):
    query = InventoryMovement.query.join(InventoryMovement.inventory).options(
        joinedload(InventoryMovement.inventory).joinedload(Inventory.product),
        joinedload(InventoryMovement.inventory).joinedload(Inventory.branch),
    )
    if product_id is not None:
        query = query.filter(Inventory.product_id == product_id)
    if branch_id is not None:
        query = query.filter(Inventory.branch_id == branch_id)
    if movement_type:
        query = query.filter(InventoryMovement.movement_type == movement_type)
    if starts_at is not None:
        query = query.filter(InventoryMovement.created_at >= starts_at)
    if ends_at is not None:
        query = query.filter(InventoryMovement.created_at < ends_at)
    total = query.count()
    column = {"created_at": InventoryMovement.created_at, "quantity": InventoryMovement.quantity, "movement_type": InventoryMovement.movement_type}[sort_by]
    query = query.order_by(column.desc(), InventoryMovement.id.desc()) if sort_order == "desc" else query.order_by(column, InventoryMovement.id)
    return query.offset(offset).limit(limit).all(), total


def add_movement(inventory, movement_type, quantity, unit_cost, reason, user_id, created_at, order_item_id=None, from_reserved=False):
    movement = InventoryMovement(inventory_id=inventory.id, order_item_id=order_item_id, movement_type=movement_type, from_reserved=from_reserved,
                                 quantity=quantity, unit_cost=unit_cost, reason=reason, performed_by_id=user_id, created_at=created_at)
    db.session.add(movement)
    return movement


def get_order_reservations(order_id):
    return [(item_id, product_id, branch_id, reserved) for item_id, product_id, branch_id, reserved, _ in get_order_stock_balances(order_id)]


def list_order_exits(order_id):
    return InventoryMovement.query.join(OrderItem, InventoryMovement.order_item_id == OrderItem.id).filter(
        OrderItem.order_id == order_id, InventoryMovement.movement_type == "EXIT",
    ).all()


def get_order_unusable_reservations(order_id):
    return db.session.query(InventoryMovement.order_item_id, Inventory.product_id, Inventory.branch_id, func.sum(InventoryMovement.quantity)).join(
        InventoryMovement.inventory,
    ).join(OrderItem, InventoryMovement.order_item_id == OrderItem.id).filter(
        OrderItem.order_id == order_id, InventoryMovement.from_reserved.is_(True),
        InventoryMovement.movement_type.in_(("DEFECT", "LOSS")),
    ).group_by(InventoryMovement.order_item_id, Inventory.product_id, Inventory.branch_id).all()


def get_order_stock_balances(order_id):
    reserved = func.sum(case(
        (InventoryMovement.movement_type == "RESERVE", InventoryMovement.quantity),
        (InventoryMovement.movement_type == "RELEASE", -InventoryMovement.quantity),
        (InventoryMovement.movement_type.in_(("EXIT", "DEFECT", "LOSS")) & InventoryMovement.from_reserved.is_(True), -InventoryMovement.quantity), else_=0,
    ))
    consumed = func.sum(case(((InventoryMovement.movement_type == "EXIT") & InventoryMovement.from_reserved.is_(True), InventoryMovement.quantity), else_=0))
    return db.session.query(InventoryMovement.order_item_id, Inventory.product_id, Inventory.branch_id, reserved, consumed).join(InventoryMovement.inventory).join(OrderItem, InventoryMovement.order_item_id == OrderItem.id).filter(
        OrderItem.order_id == order_id, InventoryMovement.movement_type.in_(["RESERVE", "RELEASE", "EXIT", "DEFECT", "LOSS"]),
    ).group_by(InventoryMovement.order_item_id, Inventory.product_id, Inventory.branch_id).all()
