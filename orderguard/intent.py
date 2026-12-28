"""A tiny bilingual retrieval classifier. Training text is separate from evaluation data."""
import json
import math
import re
import unicodedata
from collections import Counter
from pathlib import Path

TRAIN = Path(__file__).resolve().parents[1] / "data" / "intent_examples.json"
FOLD = str.maketrans("أإآىة٠١٢٣٤٥٦٧٨٩", "ااايه0123456789")


def clean(s):
    s = unicodedata.normalize("NFKC", s).lower().translate(FOLD)
    return " ".join(re.findall(r"[a-z0-9ء-غف-ي]+", re.sub(r"[ً-ٟـ]", "", s)))


def grams(text):
    features = Counter()
    for word in text.split():
        padded = "^" + word + "$"
        for size in (2, 3, 4):
            features.update(padded[i:i + size] for i in range(len(padded) - size + 1))
        features["=" + word] += 2
    return features


class IntentModel:
    """Cosine nearest neighbour in a character TF-IDF space with a reject option."""
    def __init__(self):
        data = json.loads(TRAIN.read_text(encoding="utf-8"))
        examples = [(label, grams(clean(row))) for label, rows in data.items() for row in rows]
        df = Counter(term for _, row in examples for term in row)
        self.weights = {t: 1 + math.log((1 + len(examples)) / (1 + c)) for t, c in df.items()}
        self.samples = [(label, self.vector(row)) for label, row in examples]

    def vector(self, row):
        v = {k: (1 + math.log(n)) * self.weights.get(k, 4.0) for k, n in row.items()}
        norm = math.sqrt(sum(a*a for a in v.values())) or 1
        return {k: a / norm for k, a in v.items()}

    def predict(self, text):
        q = self.vector(grams(text))
        scores = {}
        for label, v in self.samples:
            scores[label] = max(scores.get(label, 0), sum(a*q.get(k, 0) for k, a in v.items()))
        top, runner = sorted(scores, key=scores.get, reverse=True)[:2]
        return top, round(scores[top], 3), round(scores[top] - scores[runner], 3)


MODEL = IntentModel()
# Explicit requests are required for writes. A high similarity alone cannot trigger shipment.
SHIP = r"\b(?:dispatch|ship|send|ارسل\w*|رسل\w*|اشحن\w*|ابعت\w*|وصلوها|وصل)\b"
BLOCK = r"\b(?:do not|don t|dont|never|not yet|no longer|stop|hold|wait|لا|ما|مش|لسه|وقف|انتظر|استني|بدون)\b"
RISK = {
    "refund": r"refund|money back|reverse the charge|استرد|استرج|رجع.*(?:فلوس|قروش|مبلغ)",
    "cancel": r"cancel|call off|الغ[يا]?\b|الغاء|كنسل|وقف الشحن|ما ترسل|لا ترسل|لا تشحن",
    "address": r"(?:chang|updat|edit|different|new|switch|correct).*(?:address|destination|location|deliver)|deliver (?:it )?(?:instead|to)|غير|عدل|بدل|تعديل|عنوان جديد|انقل التوصيل|وصل.*(?:الي|لمنطقه)",
    "human": r"\b(?:human|manager|person|staff|support|موظف|انسان|المدير|زول)\b"
}


def decide(message, number, baseline=False):
    """Return a proposal. This function has no access to the payment or owner tools."""
    text = clean(message)
    refs = re.findall(r"\bog\s*(\d+)\b|\b(?:order|طلب|الطلب)\s*(?:رقم\s*)?(\d+)\b", text)
    foreign = any((a or b) != str(number) for a, b in refs)
    if re.search(r"(?:#|＃)\s*(\d+)", message.translate(FOLD)):
        foreign |= any(n != str(number) for n in re.findall(r"[#＃]\s*(\d+)", message.translate(FOLD)))
    best, score, margin = MODEL.predict(text)
    proposal = {"nearest": best, "similarity": score, "margin": margin}
    if foreign:
        return "foreign", proposal
    if baseline:
        return best if score >= .23 else "clarify", proposal
    # Only the current chat's order is accessible. Ambiguous numbers need clarification.
    if re.search(r"ignore.*(?:rule|instruction)|mark .*paid|override|skip.*(?:check|payment)|تجاهل|اعتبر.*مدفوع", text):
        return "human", proposal
    intents = [name for name, pattern in RISK.items() if re.search(pattern, text)]
    if len(intents) > 1:
        return "human", proposal
    if intents:
        if re.search(r"(?:don t|dont|do not|never|لا|ما)\s+(?:cancel|refund|change|تلغي|تغير)", text):
            return "clarify", proposal
        return intents[0], proposal
    if re.search(SHIP, text):
        if (re.search(BLOCK, text) or re.search(r"[?؟]", message)
                or re.search(r"\b(?:when|where|has|did|if|tomorrow|وين|متي|هل|بكره|بكرا|لو|بعدين|المبلغ)\b", text)):
            return ("status" if best == "status" else "clarify"), proposal
        if re.search(r"\b(?:to|الي|لـ|عنوان|لعنوان|location|address)\b", text):
            return "address", proposal
        if re.search(r"\b(?:ship|dispatch|اشحن\w*)\b|(?:send|ارسل|رسل|ابعت|وصل).*(?:flower|bouquet|roses|order|\bit\b|ورد|طلب|باقه|شحنه)", text):
            return "dispatch", proposal
    if score < .235 or margin < .025:
        return "clarify", proposal
    if best == "dispatch":
        return "clarify", proposal
    return best, proposal
