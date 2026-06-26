from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils.translation import gettext_lazy as _
from .managers import UserManager
from .mixins import UserOperationsMixin


class User(AbstractUser, UserOperationsMixin):
    """
    Custom user model that uses email as the username field.
    """

    username = None
    email = models.EmailField(
        _("Email Address"),
        unique=True,
        db_index=True,
        error_messages={
            "unique": _("A user with this email already exists."),
        },
    )
    first_name = models.CharField(_("First Name"), max_length=30)
    last_name = models.CharField(_("Last Name"), max_length=30)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    objects = UserManager()


class UserAddress(models.Model):
    """
    Model representing a user's address.
    """

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="addresses",
        verbose_name=_("User"),
        null=True,
        blank=True,
    )
    address_line_1 = models.CharField(_("Address Line 1"), max_length=255)
    address_line_2 = models.CharField(_("Address Line 2"), max_length=255, blank=True)
    city = models.CharField(_("City"), max_length=100)
    state = models.CharField(_("State"), max_length=100)
    country = models.CharField(_("Country"), max_length=100, default="Egypt")

    class Meta:
        verbose_name = _("User Address")
        verbose_name_plural = _("User Addresses")

    def __str__(self):
        return f"{self.user.email} - {self.city}, {self.country}"
