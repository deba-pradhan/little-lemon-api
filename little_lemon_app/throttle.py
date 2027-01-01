from rest_framework.throttling import UserRateThrottle


class MenuItemThrottle(UserRateThrottle):
    scope = 'ten'


class OtherResouceThrottle(UserRateThrottle):
    scope = 'fifty'