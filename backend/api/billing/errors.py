"""P13B slice 1 T4: the 402 error for a locked or used-up feature (ADR-P13B-003).

Body shape is the pack contract:
  {code: "feature_locked" | "entitlement_exceeded", feature, limit, used, resets_at, upsell: []}
`resets_at` is an ISO UTC string, or None when the feature never resets.
`upsell` lists active packages that grant the feature (upsell_for in the entitlements service), no prices.
"""

from rest_framework.exceptions import APIException

FEATURE_LOCKED = "feature_locked"
ENTITLEMENT_EXCEEDED = "entitlement_exceeded"


class EntitlementDenied(APIException):
    status_code = 402
    default_detail = "Feature not available."
    default_code = FEATURE_LOCKED

    def __init__(self, code, feature, limit, used, resets_at=None, upsell=None):
        super().__init__()
        self.code = code
        self.body = {
            "code": code,
            "feature": feature,
            "limit": limit,
            "used": used,
            "resets_at": resets_at.isoformat().replace("+00:00", "Z") if resets_at else None,
            "upsell": list(upsell or []),
        }
        # Set the dict as is: DRF's own detail wrapping would turn the numbers into strings.
        self.detail = self.body

    def __str__(self):
        return f"{self.code}: {self.body['feature']}"
