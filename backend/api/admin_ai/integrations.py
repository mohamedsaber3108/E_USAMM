"""T-11b integrations list: which outside services have their settings filled in.

Returns names and a state only. A setting value is never put in a response.
The list is written by hand; add a row here when a new service is wired in.
"""

from django.conf import settings

# (key, group, setting names). A setting name is also its environment variable name.
INTEGRATIONS = (
    ("stripe", "payments", ("STRIPE_SECRET_KEY", "STRIPE_WEBHOOK_SECRET")),
    ("paymob", "payments", ("PAYMOB_API_KEY", "PAYMOB_INTEGRATION_ID", "PAYMOB_HMAC_SECRET")),
    ("fawry", "payments", ("FAWRY_MERCHANT_CODE", "FAWRY_SECURITY_KEY")),
    (
        "bank_of_alexandria",
        "payments",
        (
            "BANK_OF_ALEXANDRIA_MERCHANT_ID",
            "BANK_OF_ALEXANDRIA_API_KEY",
            "BANK_OF_ALEXANDRIA_WEBHOOK_SECRET",
            "BANK_OF_ALEXANDRIA_BASE_URL",
        ),
    ),
    (
        "cognito",
        "sign_in",
        ("AWS_COGNITO_USER_POOL_ID", "AWS_COGNITO_APP_CLIENT_ID", "AWS_COGNITO_APP_CLIENT_SECRET"),
    ),
    ("google_oauth", "sign_in", ("GOOGLE_OAUTH_CLIENT_ID",)),
    ("github_oauth", "sign_in", ("GITHUB_OAUTH_CLIENT_ID", "GITHUB_OAUTH_CLIENT_SECRET")),
    ("career_api", "api", ("CAREER_API_KEY",)),
)


def _is_set(name):
    return str(getattr(settings, name, "") or "").strip() != ""


def build_status():
    """List of {key, group, state, vars:[{name, set}]}. state: set, partial or not_set."""
    out = []
    for key, group, names in INTEGRATIONS:
        flags = [{"name": n, "set": _is_set(n)} for n in names]
        count = sum(1 for f in flags if f["set"])
        state = "set" if count == len(flags) else ("not_set" if count == 0 else "partial")
        out.append({"key": key, "group": group, "state": state, "vars": flags})
    return out
