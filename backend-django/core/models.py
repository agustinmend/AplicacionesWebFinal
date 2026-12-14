from django.db import models


class User(models.Model):
    auth0_sub = models.CharField(max_length=255, unique=True)
    full_name = models.CharField(max_length=150)
    email = models.CharField(max_length=255, null=True, blank=True)

    class Meta:
        db_table = "users"
