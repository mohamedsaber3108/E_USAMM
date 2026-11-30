from api.core.throttles import ClientIPAnonRateThrottle


class CustomForgetPasswordSustained(ClientIPAnonRateThrottle):
    scope = "forget_password"
