"""Offline ingress adapters for signed test payloads. No outbound calls or public server."""

import hashlib
import hmac
import json
import re
from dataclasses import dataclass

from .agent import handle


@dataclass(frozen=True)
class Binding:
    """Trusted, pre-provisioned association for one synthetic order."""

    token: str
    line_id: str
    sender: str
    payment_intent: str


def singleton(seq):
    if not isinstance(seq, list) or len(seq) != 1:
        raise ValueError("Only a single sandbox event is accepted")
    return seq[0]


def whatsapp(path, binding, raw, signature, key, *, llm=None):
    """Accept only a single text message on the configured test conversation."""
    if not key or not isinstance(raw, bytes) or len(raw) > 65536:
        raise ValueError("Missing test secret or invalid body")
    expected = "sha256=" + hmac.new(key, raw, hashlib.sha256).hexdigest()
    if (
        not isinstance(signature, str)
        or not signature.isascii()
        or not hmac.compare_digest(expected, signature)
    ):
        raise ValueError("Invalid WhatsApp signature")
    try:
        event = json.loads(raw)
        change = singleton(singleton(event["entry"])["changes"])
        value = change["value"]
        message = singleton(value["messages"])
        text, mid = message["text"]["body"], message["id"]
        if (
            event["object"] != "whatsapp_business_account"
            or change["field"] != "messages"
            or value["messaging_product"] != "whatsapp"
            or not binding.line_id
            or value["metadata"]["phone_number_id"] != binding.line_id
            or not binding.sender
            or message["from"] != binding.sender
            or message["type"] != "text"
            or not isinstance(text, str)
            or not 0 < len(text.strip()) <= 500
            or not isinstance(mid, str)
            or not 0 < len(mid) <= 256
        ):
            raise ValueError("Unbound or unsupported message")
    except (KeyError, TypeError) as exc:
        raise ValueError("Invalid WhatsApp event") from exc
    return handle(
        path,
        binding.token,
        {"type": "chat", "text": text.strip()},
        source_id="wa:" + mid,
        llm=llm,
    )


def stripe_test(path, binding, raw, signature, secret):
    """Only accept test-mode succeeded receipts for a pre-bound PaymentIntent."""
    import stripe

    if not secret or not isinstance(raw, bytes) or len(raw) > 65536:
        raise ValueError("Missing test secret or invalid body")
    try:
        event = stripe.Webhook.construct_event(raw, signature, secret, tolerance=300)
        obj = event["data"]["object"]
        amount, currency = obj["amount_received"], obj["currency"]
        if (
            event["object"] != "event"
            or event["type"] != "payment_intent.succeeded"
            or event["livemode"] is not False
            or obj["livemode"] is not False
            or obj["object"] != "payment_intent"
            or obj["status"] != "succeeded"
            or not binding.payment_intent
            or obj["id"] != binding.payment_intent
            or type(amount) is not int
            or not 0 < amount < 10**12
            or not isinstance(currency, str)
            or not re.fullmatch("[a-zA-Z]{3}", currency)
            or not isinstance(event["id"], str)
            or not 0 < len(event["id"]) <= 256
        ):
            raise ValueError("Invalid or unbound test receipt")
    except (
        KeyError,
        TypeError,
        AttributeError,
        stripe.SignatureVerificationError,
    ) as exc:
        raise ValueError("Invalid or unsigned Stripe event") from exc
    return handle(
        path,
        binding.token,
        {
            "type": "gateway",
            "id": "stripe:" + event["id"],
            "amount": amount,
            "currency": currency.upper(),
        },
    )
