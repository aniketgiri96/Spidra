import stripe
from fastapi import APIRouter, Request, HTTPException
from sqlalchemy import select, update

from api.config import get_settings
from db.models import User
from db.session import async_session_factory
from billing.stripe_client import PLANS

router = APIRouter()


@router.post("/webhooks/stripe")
async def stripe_webhook(request: Request):
    settings = get_settings()
    payload = await request.body()
    sig_header = request.headers.get("stripe-signature")

    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, settings.stripe_webhook_secret
        )
    except (ValueError, stripe.error.SignatureVerificationError):
        raise HTTPException(status_code=400, detail="Invalid webhook signature")

    if event["type"] == "customer.subscription.created":
        await _handle_subscription_change(event["data"]["object"])
    elif event["type"] == "customer.subscription.updated":
        await _handle_subscription_change(event["data"]["object"])
    elif event["type"] == "customer.subscription.deleted":
        await _handle_subscription_cancelled(event["data"]["object"])
    elif event["type"] == "invoice.payment_succeeded":
        await _handle_payment_success(event["data"]["object"])

    return {"status": "ok"}


async def _handle_subscription_change(subscription):
    customer_id = subscription["customer"]
    plan_name = _get_plan_from_price(subscription["items"]["data"][0]["price"]["id"])

    async with async_session_factory() as db:
        await db.execute(
            update(User).where(User.stripe_customer_id == customer_id).values(
                plan=plan_name,
                stripe_subscription_id=subscription["id"],
                credits_remaining=PLANS.get(plan_name, {}).get("credits", 500),
            )
        )
        await db.commit()


async def _handle_subscription_cancelled(subscription):
    customer_id = subscription["customer"]
    async with async_session_factory() as db:
        await db.execute(
            update(User).where(User.stripe_customer_id == customer_id).values(
                plan="free", credits_remaining=500, stripe_subscription_id=None
            )
        )
        await db.commit()


async def _handle_payment_success(invoice):
    customer_id = invoice["customer"]
    async with async_session_factory() as db:
        result = await db.execute(select(User).where(User.stripe_customer_id == customer_id))
        user = result.scalar_one_or_none()
        if user:
            plan_credits = PLANS.get(user.plan, {}).get("credits", 500)
            user.credits_remaining = plan_credits
            await db.commit()


def _get_plan_from_price(price_id: str) -> str:
    for plan_name, plan_info in PLANS.items():
        if plan_info.get("price_id") == price_id:
            return plan_name
    return "free"
