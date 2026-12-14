from django.db import models


class User(models.Model):
    id = models.BigAutoField(primary_key=True)
    auth0_sub = models.CharField(max_length=255, unique=True)
    full_name = models.CharField(max_length=150)
    email = models.CharField(max_length=255, null=True, blank=True)

    class Meta:
        db_table = 'content"."users'
        verbose_name = "Usuario"
        verbose_name_plural = "Usuarios"

    def __str__(self):
        return self.full_name
