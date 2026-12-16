from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import joinedload

from ..extensions import db
from ..models.branch import Branch
from ..models.inventory import Inventory
from ..models.product import Product


def list_inventory(search, branch_id, category_id, low_stock, only_active, offset, limit, sort_by, sort_order):
    query = Inventory.query.join(Inventory.product).join(Inventory.branch).options(
        joinedload(Inventory.product).joinedload(Product.category), joinedload(Inventory.branch),
    )
    if search:
        query = query.filter(Product.name.ilike(search, escape="\\"))
    if branch_id is not None:
        query = query.filter(Inventory.branch_id == branch_id)
    if category_id is not None:
        query = query.filter(Product.category_id == category_id)
    if low_stock is not None:
        condition = Inventory.available_quantity <= Inventory.minimum_stock
        query = query.filter(condition if low_stock else ~condition)
    if only_active:
        query = query.filter(Product.is_active.is_(True))
    total = query.count()
    column = {"product_name": Product.name, "branch_name": Branch.name, "available_quantity": Inventory.available_quantity,
              "reserved_quantity": Inventory.reserved_quantity, "defective_quantity": Inventory.defective_quantity, "minimum_stock": Inventory.minimum_stock}[sort_by]
    query = query.order_by(column.desc(), Inventory.id.desc()) if sort_order == "desc" else query.order_by(column, Inventory.id)
    return query.offset(offset).limit(limit).all(), total


def get_inventory(inventory_id):
    return Inventory.query.options(joinedload(Inventory.product).joinedload(Product.category), joinedload(Inventory.branch)).filter_by(id=inventory_id).first()


def lock_inventory(product_id, branch_id, create=False):
    if create:
        statement = insert(Inventory).values(product_id=product_id, branch_id=branch_id, available_quantity=0, reserved_quantity=0, defective_quantity=0, minimum_stock=0)
        db.session.execute(statement.on_conflict_do_nothing(index_elements=[Inventory.product_id, Inventory.branch_id]))
    return Inventory.query.filter_by(product_id=product_id, branch_id=branch_id).with_for_update().first()


def get_product_inventories(product_ids, branch_id):
    return Inventory.query.filter(Inventory.product_id.in_(product_ids), Inventory.branch_id == branch_id).all()
