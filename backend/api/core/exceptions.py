from django.utils.translation import gettext_lazy as _
from rest_framework.exceptions import APIException


class ConflictError(APIException):
    """
    Exception raised for conflict errors (HTTP 409).
    """

    status_code = 409
    default_detail = _("Conflict error.")
    default_code = "conflict_error"
