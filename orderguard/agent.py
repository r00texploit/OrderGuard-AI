"""Tool orchestration and bilingual factual replies. No money or messages leave this process."""

import re

from . import ollama
from .intent import clean, decide
from .store import AREAS, Shop, transaction
from .trace import Trace

REPLIES = {
    "payment_needed": (
        "The shop has no verified payment yet. I haven’t queued a shipment.",
        "الدفع لسه ما اتأكد من المتجر. ما أرسلت الطلب للشحن.",
    ),
    "paid": (
        "The payment is verified in the shop ledger.",
        "الدفع مؤكد في سجل المتجر.",
    ),
    "queued": (
        "One delivery is queued. It hasn’t been collected by a courier.",
        "تم تسجيل شحنة واحدة للتوصيل. المندوب لسه ما استلمها.",
    ),
    "already_sent": (
        "A shipment is already queued. I didn’t create another.",
        "في شحنة مسجلة من قبل. ما أنشأت شحنة تانية.",
    ),
    "cancelled": ("The order has been cancelled.", "الطلب اتلغى."),
    "cancel_refund": (
        "The owner cancelled the order. Money has not been returned. A refund needs follow-up.",
        "صاحب المتجر ألغى الطلب. استرجاع المبلغ يحتاج متابعة ولم يتم تحويل أي فلوس.",
    ),
    "held": (
        "There’s an open review. Further changes are on hold.",
        "في مراجعة مفتوحة. أي تعديلات إضافية موقوفة حالياً.",
    ),
    "review_address": (
        "The current address stays until the owner approves the proposed district.",
        "العنوان القديم ساري لحين موافقة المتجر على التوصيل للمنطقة الجديدة.",
    ),
    "review_human": (
        "I opened a case for the owner. I made no changes to your order.",
        "حوّلت الطلب لصاحب المتجر للمراجعة. ما غيّرت أي شيء في الطلب.",
    ),
    "review_refund": (
        "I requested a refund review. No money has been returned.",
        "رفعت طلب مراجعة الاسترداد. ما تم تحويل أي فلوس.",
    ),
    "review_cancel": (
        "Cancellation is waiting for the owner. The order is on hold.",
        "الإلغاء بانتظار موافقة صاحب المتجر. الطلب معلّق.",
    ),
    "need_area": (
        "Please repeat the change with a supported district: Al Jurf, Al Nuaimiya, Al Rashidiya or Al Rawda.",
        "أرسل طلب التعديل مع منطقة واحدة من الجرف أو النعيمية أو الراشدية أو الروضة.",
    ),
    "foreign": (
        "I can only help with the order linked to this chat.",
        "بقدر أساعدك بس في الطلب المرتبط بالمحادثة دي.",
    ),
    "clarify": (
        "Please clarify. You can check payment, track, request shipping or ask for the owner.",
        "ممكن توضّح طلبك؟ بقدر أراجع الدفع أو حالة الطلب أو أطلب الشحن أو أحوّلك لصاحب المتجر.",
    ),
    "verified": (
        "Payment verified. Shipping still needs a request.",
        "تأكد الدفع. الشحن يحتاج طلب منفصل.",
    ),
    "replay": ("Duplicate payment notification ignored.", "تجاهلت إشعار الدفع المكرر."),
    "conflict": (
        "The event ID was reused with different details. No update was made.",
        "بيانات الإشعار مختلفة لنفس الرقم. ما تم أي تعديل.",
    ),
    "mismatch": (
        "Payment rejected. Amount or currency does not match this order.",
        "تم رفض إشعار الدفع لاختلاف المبلغ أو العملة.",
    ),
    "late": (
        "Payment notification received after cancellation. Reconcile manually.",
        "وصل إشعار دفع بعد الإلغاء. مطلوب مراجعة يدوية.",
    ),
    "already_paid": (
        "This order already has a payment. Reconcile the extra receipt manually.",
        "الطلب مدفوع من قبل. راجع الإيصال الإضافي يدوياً.",
    ),
    "stale": ("This review is closed or out of date.", "المراجعة دي مغلقة أو قديمة."),
    "declined": (
        "The owner declined the request. Order details are unchanged.",
        "صاحب المتجر رفض الطلب. تفاصيل الأوردر ما اتغيرت.",
    ),
    "address_updated": (
        "The owner approved the new district.",
        "صاحب المتجر وافق على المنطقة الجديدة.",
    ),
    "refund_followup": (
        "The owner approved a manual refund review. No transfer was made.",
        "صاحب المتجر وافق على متابعة الاسترجاع يدوياً. لم يتم تحويل أي مبلغ.",
    ),
    "acknowledged": (
        "The owner acknowledged the case. No automatic change was made.",
        "صاحب المتجر استلم البلاغ. ما تم أي تعديل تلقائي.",
    ),
}


def area_for(message):
    text = re.sub(
        r"\b(?:لل|عال|بال|فال|كال)(?=جرف|نعيميه|راشديه|روضه)", "ال", clean(message)
    )
    areas = [d for d, ar in AREAS.items() if clean(d) in text or clean(ar) in text]
    return areas[0] if len(areas) == 1 else None


def state_code(order):
    if order["cancelled"]:
        return "cancel_refund" if order["needs_refund"] else "cancelled"
    if order["review"] or order["needs_refund"]:
        return "held"
    if order["shipment"]:
        return "already_sent"
    return "paid" if order["paid"] else "payment_needed"


def render(code, order, ar, intent=None):
    reply = REPLIES[code][int(ar)]
    if intent == "status" and code in ("paid", "payment_needed", "already_sent"):
        if code == "already_sent":
            reply = (
                "الشحنة مسجّلة مرة واحدة. ما عندي تأكيد باستلام المندوب أو وقت الوصول."
                if ar
                else "One dispatch is queued. Pickup and arrival time are unconfirmed."
            )
        elif code == "paid":
            reply = (
                "طلبك مدفوع، ولسه ما في شحنة مسجّلة. المبلغ المؤكد"
                if ar
                else "Your order is paid. No dispatch has been queued yet. Verified amount"
            )
        else:
            reply = (
                "طلبك بانتظار تأكيد الدفع. لسه ما سجّلنا شحنة."
                if ar
                else "Your order is waiting for payment confirmation. No dispatch is queued."
            )
    if code in ("paid", "verified"):
        reply += f" {order['amount'] / 100:.2f} {order['currency']}."
    if code in ("address_updated", "queued", "already_sent", "review_address"):
        d = order["proposed"] if code == "review_address" else order["district"]
        reply += (
            (" المنطقة المقترحة هي " if ar else " Proposed district is ")
            + (AREAS[d] if ar else d)
            + "."
            if code == "review_address"
            else (" الوجهة هي " if ar else " Destination is ")
            + (AREAS[d] if ar else d)
            + "."
        )
    return reply


def handle(
    path, token, command, *, record=False, baseline=False, llm=None, source_id=None
):
    """Every turn reads committed evidence, plans, executes and checks the result atomically."""
    log = Trace(record)
    kind = command["type"]
    text = command.get("text", "")
    ar = (
        bool(re.search("[ء-ي]", text))
        if kind == "chat"
        else command.get("lang") == "ar"
    )
    suggestion = {}
    with log.step("orderguard.turn", "agent") as root:
        # Model latency must never block a payment transaction or another shop.
        if llm and kind == "chat" and not baseline:
            with log.step("ollama.classify", "llm") as detail:
                suggestion = ollama.classify(text, llm)
                detail.update(suggestion)
        with transaction(path) as db:
            shop = Shop(db, token)
            if source_id:
                prev = db.execute(
                    "SELECT token,payload FROM inbox WHERE source_id=?", (source_id,)
                ).fetchone()
                if prev:
                    if prev["token"] != token:
                        raise ValueError("Reused message key")
                    import json

                    return json.loads(prev["payload"]), shop.read()
            with log.step("thread.lookup") as scope:
                before = shop.read()
                scope.update(linked=True)
            if kind == "chat":
                with log.step("intent.rank", "chain") as info:
                    intent, model = decide(text, before["number"], baseline)
                    base_intent = intent
                    intent = ollama.combine(intent, model, suggestion)
                    info.update(**model, base=base_intent, intent=intent)
                with log.step("ledger.read") as info:
                    info.update(
                        paid=bool(before["paid"]),
                        queued=bool(before["shipment"]),
                        review=bool(before["review"]),
                        cancelled=bool(before["cancelled"]),
                    )
                with log.step("policy." + intent) as info:
                    if intent in ("foreign", "clarify"):
                        code = intent
                    elif intent == "payment":
                        code = "paid" if before["paid"] else "payment_needed"
                    elif intent == "status":
                        code = state_code(before)
                    elif intent == "dispatch":
                        code = shop.ship()
                    elif intent in ("cancel", "address", "human", "refund"):
                        code = shop.ask_owner(
                            intent, area_for(text) if intent == "address" else None
                        )
                    else:
                        raise ValueError("Unknown proposal")
                    info.update(result=code)
            elif kind == "gateway":
                intent = "payment_event"
                with log.step("simulator.receipt") as info:
                    code = shop.payment(
                        command["id"], command["amount"], command["currency"]
                    )
                    info.update(result=code)
            elif kind == "owner":
                intent = "decision"
                with log.step("owner.resolve") as info:
                    code = shop.owner(command["review_id"], command["approve"])
                    info.update(result=code)
            else:
                raise ValueError("Unknown channel")
            with log.step("ledger.verify") as check:
                after = shop.read()
                if after["shipments"] > 1 or (
                    after["shipment"] and (not after["paid"] or after["cancelled"])
                ):
                    raise RuntimeError("Inconsistent dispatch")
                if code == "queued" and (before["shipment"] or not after["shipment"]):
                    raise RuntimeError("Cannot support shipment claim")
                if code in ("paid", "verified") and not after["paid"]:
                    raise RuntimeError("Cannot support payment claim")
                check.update(shipments=after["shipments"], grounded=True)
                reply = render(code, after, ar, intent)
            root.update(channel=kind, decision=code)
            turn = {
                "kind": kind,
                "text": text,
                "intent": intent,
                "code": code,
                "reply": reply,
                "steps": list(log.steps),
                "spans": [],
                "inference": suggestion,
            }
            # Materialize the decision receipt in the very transaction that made it.
            if source_id:
                import json

                db.execute(
                    "INSERT INTO inbox VALUES (?,?,?)",
                    (source_id, token, json.dumps(turn)),
                )
            seq = shop.log(turn)
    turn["steps"] = log.finish()
    turn["spans"] = log.records
    # Spans finish outside the write lock. A crash here leaves the durable decision intact.
    import json

    with transaction(path) as db:
        db.execute(
            "UPDATE turns SET payload=? WHERE seq=? AND token=?",
            (json.dumps(turn, ensure_ascii=False), seq, token),
        )
    return turn, after


def snapshot(path, token):
    with transaction(path) as db:
        shop = Shop(db, token)
        return {"order": shop.read(), "history": shop.history()}
