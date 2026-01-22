from domain.entitlement_entities import Capability, PlanDefinition, SubscriptionTier, UserEntitlements

PlanCapability = Capability

PLAN_MATRIX = {
    SubscriptionTier.BASIC: PlanDefinition(
        tier=SubscriptionTier.BASIC,
        name="Basic Plan",
        capabilities={
            Capability.CAN_SELECT_LADY_DRIVER.value: False,
            Capability.EXTRA_CABIN_BAG_ALLOWED.value: False,
            Capability.MAX_BOOKING_WINDOW_HOURS.value: 2,
            Capability.ELITE_MATCH.value: False,
            Capability.PRIORITY_SUPPORT.value: False,
            Capability.MULTI_CITY_BOOKING.value: False,
            Capability.CANCELLATION_WAIVER.value: False,
            Capability.SURGE_PRICE_PROTECTION.value: False,
        },
        enabled=True,
    ),
    SubscriptionTier.PREMIUM: PlanDefinition(
        tier=SubscriptionTier.PREMIUM,
        name="Premium Plan",
        capabilities={
            Capability.CAN_SELECT_LADY_DRIVER.value: True,
            Capability.EXTRA_CABIN_BAG_ALLOWED.value: True,
            Capability.MAX_BOOKING_WINDOW_HOURS.value: 168,
            Capability.ELITE_MATCH.value: True,
            Capability.PRIORITY_SUPPORT.value: True,
            Capability.MULTI_CITY_BOOKING.value: False,
            Capability.CANCELLATION_WAIVER.value: True,
            Capability.SURGE_PRICE_PROTECTION.value: True,
        },
        enabled=True,
    ),
    SubscriptionTier.ENTERPRISE: PlanDefinition(
        tier=SubscriptionTier.ENTERPRISE,
        name="Enterprise Plan",
        capabilities={
            Capability.CAN_SELECT_LADY_DRIVER.value: True,
            Capability.EXTRA_CABIN_BAG_ALLOWED.value: True,
            Capability.MAX_BOOKING_WINDOW_HOURS.value: 720,
            Capability.ELITE_MATCH.value: True,
            Capability.PRIORITY_SUPPORT.value: True,
            Capability.MULTI_CITY_BOOKING.value: True,
            Capability.CANCELLATION_WAIVER.value: True,
            Capability.SURGE_PRICE_PROTECTION.value: True,
        },
        enabled=True,
    ),
}
