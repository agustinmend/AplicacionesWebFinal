from ..repositories import branches, catalog, product_categories
from . import products, promotions
from .errors import NotFoundError
from .validation import pagination, parse_id, search_pattern


def _references(category_id=None, branch_id=None):
    category_id = parse_id(category_id, "category_id") if category_id not in (None, "") else None
    branch_id = parse_id(branch_id, "branch_id") if branch_id not in (None, "") else None
    if category_id is not None and product_categories.get_category(category_id) is None:
        raise NotFoundError("Categoría no encontrada.")
    if branch_id is not None and branches.get_branch(branch_id) is None:
        raise NotFoundError("Sucursal no encontrada.")
    return category_id, branch_id


def load_availability(items, branch_id=None):
    selected_branches = [branch for branch in branches.list_branches() if branch_id is None or branch.id == branch_id]
    balances = {(stock.product_id, stock.branch_id): stock.available_quantity for stock in catalog.availability([item.id for item in items], branch_id)}
    for item in items:
        item.public_availability = [(branch, balances.get((item.id, branch.id), 0) > 0 if item.tracks_stock else None) for branch in selected_branches]
    return items


def list_products(search="", category_id=None, branch_id=None, brand="", material="", color="", size="", page="1", limit="20", sort_by="name", sort_order="asc"):
    page, limit = pagination(page, limit, sort_by, sort_order, ("name", "sale_price"))
    category_id, branch_id = _references(category_id, branch_id)
    characteristics = {field: search_pattern(value) for field, value in (("brand", brand), ("material", material), ("color", color), ("size", size))}
    items, total = catalog.list_products(search_pattern(search), category_id, characteristics, (page - 1) * limit, limit, sort_by, sort_order, branch_id=branch_id)
    return load_availability(items, branch_id), total, page, limit


def get_product(product_id, branch_id=None):
    _, branch_id = _references(branch_id=branch_id)
    return load_availability([products.get_product(product_id)], branch_id)[0]


def list_categories():
    return product_categories.list_categories()


def list_branches():
    return branches.list_branches()


def list_promotions(**params):
    return promotions.list_promotions(only_current=True, **params)
