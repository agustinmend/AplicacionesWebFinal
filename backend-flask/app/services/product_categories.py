from ..repositories import product_categories as category_repository


def list_categories():
    return category_repository.list_categories()
