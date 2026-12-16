from core.models import Customer, User


def lock_user(auth0_sub):
    return User.objects.select_for_update().filter(auth0_sub=auth0_sub).first()


def lock_customer(customer_id):
    return Customer.objects.select_for_update().filter(pk=customer_id).first()


def customer_for_user(user_id):
    return Customer.objects.filter(user_id=user_id).first()


def save_customer(customer):
    customer.save(update_fields=["user"])
    return customer
