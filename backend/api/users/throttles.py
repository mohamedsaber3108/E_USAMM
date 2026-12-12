from rest_framework.throttling import UserRateThrottle

from api.core.throttles import ClientIPAnonRateThrottle


class CustomForgetPasswordSustained(ClientIPAnonRateThrottle):
    scope = "forget_password"


class AdminPiiExportThrottle(UserRateThrottle):
    """P06-S2-T05: asking for and downloading a learner export, per staff user."""
    scope = "admin_pii_export"


class AdminDirectorySearchThrottle(UserRateThrottle):
    """P06-S2-T06 fix r1: directory searches, per staff user."""
    scope = "admin_directory_search"


class AdminPiiRevealThrottle(UserRateThrottle):
    """P06-S2-T06: showing one learner's unmasked contact data, per staff user."""
    scope = "admin_pii_reveal"
