import stripe
from api.config import get_settings

PLANS = {
    "free": {"credits": 500, "rate_limit": 10},
    "starter": {"credits": 50000, "rate_limit": 60, "price_id": "price_starter"},
    "pro": {"credits": 250000, "rate_limit": 200, "price_id": "price_pro"},
    "enterprise": {"credits": 1000000, "rate_limit": 1000, "price_id": "price_enterprise"},
}


class StripeClient:
    def __init__(self):
        settings = get_settings()
        stripe.api_key = settings.stripe_secret_key

    async def create_customer(self, email: str) -> str:
        customer = stripe.Customer.create(email=email)
        return customer.id

    async def create_subscription(self, customer_id: str, plan: str) -> dict:
        plan_info = PLANS.get(plan)
        if not plan_info or "price_id" not in plan_info:
            raise ValueError(f"Invalid plan: {plan}")

        subscription = stripe.Subscription.create(
            customer=customer_id,
            items=[{"price": plan_info["price_id"]}],
        )
        return {
            "subscription_id": subscription.id,
            "status": subscription.status,
            "plan": plan,
            "credits": plan_info["credits"],
        }

    async def cancel_subscription(self, subscription_id: str) -> dict:
        subscription = stripe.Subscription.modify(
            subscription_id, cancel_at_period_end=True,
        )
        return {"status": subscription.status}
