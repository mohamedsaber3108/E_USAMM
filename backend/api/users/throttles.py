from rest_framework.throttling import AnonRateThrottle


class CustomForgetPasswordSustained(AnonRateThrottle):
    scope = "forget_password"
