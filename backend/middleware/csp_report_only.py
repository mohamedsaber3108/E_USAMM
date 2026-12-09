"""
Content-Security-Policy-Report-Only header (P09-S2-T18).

Report-only: the browser never blocks anything, it only posts violations to
settings.CSP_REPORT_PATH. Live behaviour does not change. A response that
already carries the header keeps its own value.

Settings: CSP_REPORT_ONLY_ENABLED (default true), CSP_REPORT_ONLY_POLICY, CSP_REPORT_PATH.
"""

from django.conf import settings

HEADER = "Content-Security-Policy-Report-Only"


def build_policy():
    policy = (getattr(settings, "CSP_REPORT_ONLY_POLICY", "") or "").strip().rstrip(";")
    path = getattr(settings, "CSP_REPORT_PATH", "")
    if not policy:
        return ""
    return f"{policy}; report-uri {path}" if path else policy


class CspReportOnlyMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if getattr(settings, "CSP_REPORT_ONLY_ENABLED", False) and HEADER not in response:
            policy = build_policy()
            if policy:
                response[HEADER] = policy
        return response
