from core.models import Branch


def get_branch(branch_id):
    return Branch.objects.filter(pk=branch_id).first()


def list_branches():
    return Branch.objects.order_by("name", "id")
