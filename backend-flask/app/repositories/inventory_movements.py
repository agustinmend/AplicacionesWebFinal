from sqlalchemy.orm import joinedload

from ..extensions import db
from ..models.inventory import Inventory
from ..models.inventory_movement import InventoryMovement
from ..models.product import Product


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


def add_movement(inventory, movement_type, quantity, unit_cost, reason, user_id, created_at):
    movement = InventoryMovement(inventory_id=inventory.id, movement_type=movement_type, from_reserved=False,
                                 quantity=quantity, unit_cost=unit_cost, reason=reason, performed_by_id=user_id, created_at=created_at)
    db.session.add(movement)
    return movement
