"""Context cues for a bilingual shop. The model cannot widen the dispatch grammar."""

import re


def matches(pattern, text):
    return bool(re.search(r"\b(?:" + pattern + r")\b", text))


# Formulaic politeness is removed as a unit. A standalone conditional stays intact.
COURTESY = re.compile(
    r"\b(?:لو سمحت(?:وا|و|ي)?|من فضلك(?:م|ن)?|بعد اذنك(?:م)?|الله يخليك(?:م)?|"
    r"لو تكرمت(?:وا|و|ي)?|يعطيك(?:م)? العافيه|مشكور(?:ين)?|يا جماعه|ياخ(?:ي)?|بالله(?: عليك(?:م|ن)?)?)\b"
)
PRODUCT = r"(?:ال)?(?:طلب(?:ي|يه|يتي|يه بتاعتي)?|اوردر(?:ي)?|باقه|ورد|ورود|زهور|بوكيه|شحنه|طلبيه|جوري|هديه)"
NOW = (
    r"هس[يعه]|هساع|اسي|الان|الحين|دحين|دلوقتي|دلوقت|حالا|هلق|هلا|هسه|فورا|اليوم|الليله"
)
# A lone payment claim or an interrogative can never authorize shipping.
IMPERATIVE = r"(?:ارسل|رسل|ابعت|ابعث|اشحن|طرش|دز|وصل|طلع)(?:وا|و|ي)?(?:لي|لنا)?"
MESSAGE = re.compile(
    rf"(?:(?:انا |خلاص )?(?:دفعت|تم الدفع)(?: ليكم| خلاص)? )?"
    rf"(?:(?:ارجوك|يلا|طيب) )?(?:(?:{NOW}) )?"
    rf"(?P<verb>{IMPERATIVE})(?: لي| لينا| لنا)? (?P<item>{PRODUCT}|الorder|order|bouquet)"
    rf"(?: بتاعي| تبعي| حقي| دا| ده)?(?: لي| لينا| لنا)?"
    rf"(?: (?:{NOW}|مره تانيه|تاني|كمان مره|خلاص|شكرا)){{0,2}}"
)
PAY = (
    r"(?:ال)?(?:فلوس|قروش|مصاري|مصريات|مبلغ|دفعه?|تحويل|حواله|ايصال|فاتوره|فيزا|دفعات|بنك|بنكك|بطاقه|كرت|شيك التحويل)(?:ي|نا|كم)?"
    r"|(?:ع|ب|لل|بال|عال|وال|فال)(?:دفعه?|تحويل|حواله|بنكك|فيزا|بطاقه|ايصال|مبلغ)"
    r"|(?:انا )?(?:دفعت|دافعه?|اندفع|اتدفع|حولت|حوالتي|سددت|اتخصم|انخصم|خصموا?|سحبوا?|انسحب|اتسحب|خصمتم|تحولت|انخصمت|انخصموا|انخصملي|مدفوع|مسدد|متخصم|وصلتكم الدفعه)\w*"
    r"|paid|payment|money|funds|transfer|transaction|debited|charge[d]?|receipt|invoice|bill|proof|link"
)
REFUND = (
    r"(?:ا|ب|با|ن|ت|ي)?(?:سترد|سترجع)\w*|استرداد|استرجاع|ريفاند|refund\w*|money back|reverse the charge"
    r"|(?:رد|ترد|يرد)(?:ون|ونا|وا|و|ولي|لي|ين|ها|وها)? .{0,22}(?:فلوس|قروش|مبلغ|مصاري|مصريات|دفعه)\w*"
    r"|(?:ا|ت|ب|ي)?رجع\w* .{0,28}(?:فلوس|قروش|مبلغ|مصاري|مصريات|دفعه)\w*"
    r"|(?:ال)?(?:فلوس|قروش|مبلغ|مصاري|مصريات|دفعه)\w* .{0,18}(?:ترجع|ترجعو|يرجع|يرجعو|رجعوا)\w*"
)
CANCEL = r"(?:ب|ه|ن|ي|ا|ت)?(?:الغي|لغي|الغاء|الغ|لغو|الغو|كنسل|كانسل)(?:و|وا|لي|ه|ها|ولي|ي|يلي|هالي|هولي)?|وقف الشحن|بطلوا الطلب|cancel\w*|call off"
HUMAN = (
    r"(?:ال|ب|بال|لل|عال|ل)?(?:مدير|مشرف|ادمن|اداره|موظف|موظفه|مس[ؤوئ]ول|صاحب المحل|صاحب المتجر|خدمه العملاء|خدمه الزباين|انسان|بشر(?:ي|يه)?\b|سوبرفايزر)\w*"
    r"|(?:اكلم|كلم|اتكلم|اتواصل|احكي|اتحدث|حولني|وصلني|احجي)\w* (?:مع )?(?:حد|حدا|احد|واحد|زول|شخص|ناس|فريق|المندوب|الفرع|المحل)\w*"
    r"|(?:حد|زول|شخص|حدا|احد) (?:يرد|يكلمني|يتواصل|يحكي|من (?:المحل|الفرع|عندكم|فريقكم))\w*"
    r"|human|manager|person|staff|support|agent|shopkeeper|representative|supervisor"
)
ADDRESS = (
    r"(?:ا|ب|ن|ح|ت|اب|بت|با)?(?:غير|عدل|بدل|حول|انقل|تعديل|تغيير|تبديل)\w* .{0,26}(?:عنوان|المنطقه|المكان|مكان|موقع|لوكيشن|وجهه|location|address|الجرف|الروضه|النعيميه|الراشديه)\w*"
    r"|عنوان جديد|انقل التوصيل|(?:ال)?(?:عنوان|لوكيشن|وجهه|موقع)\w* (?:جديد|غلط|اتغير|تغير|خطا|بدلو|عدلو)\w*"
    r"|(?:chang\w*|updat\w*|edit|different|new|switch|correct) .*(?:address|destination|location|delivery)|deliver (?:it )?(?:instead|to)\b"
)
WHERE = (
    r"وين(?:و|ه|ها|كم)?|فين(?:ه|ها|كم)?|امتي|ايمتي|متي|شو صار|شنو (?:ال)?حاصل|شو وضع|وش صار|شصار|ايه اخبار|اخر اخبار|وصلت لفين|حدي وين"
    r"|كم الساعه|الساعه كم|واصله? وين|شصار علي|قد ايه|حاله|تاخير|تتبع|معاد|موعد|ماشه كيف|اتشحن\w*|طلع\w* ولا"
    r"|tracking|status|details|order number|order id|eta|any (?:news|updates?)|where|how long|when (?:will|is|are|does)"
)
DRIVER = r"(?:ال)?(?:مندوب|سايق|سائق|موصل|دليفري|كابتن|سواق|درايفر|كوريير)\w*|(?:ال)?(?:ب|بي|ح|ه|ي|بت|رح ي|عم ي)?(?:يوصل|توصل|بوصل|بصل)\w*|driver|rider|courier"
STOP = (
    r"(?:ما|لا|مش|مو|مب|مات|مت|لازم ما|وما|فلا|ولا ت)\s*(?:ت|ي|ا|ب|ن)?(?:شحن|رسل|طرش|بعت|بعث|وصل|لغ|كنسل|غير|عدل|بدل|رجع|رد|دز|طلع|لغي|سترجع|سترد|تلغي)\w*"
    r"|(?:مش|مو|مب|ما) (?:عايز\w*|عاوز\w*|داير\w*|ابغي|ابي|اريد|بدي|باغي|تبي)\b"
    r"|(?:بلا|اوعي|اوعك|اياك|بلاش|انتظر\w*|استن\w*|استني|اصبر\w*|تمهل\w*|خليها بعدين|خليكم واقفين)"
    r"|do not|don t|dont|hold|hold off|not yet|wait|never|no longer|stop"
)
CONDITION = r"اذا|لو|لما|لمن|لحد|لين|بشرط|بعد ما|اول ما|بس ادفع|لحدي|قبل ما|شرط|اذا ما|لحتى|بس اوصل|بعدين|بكره|بكرا|باجر|غدا|tomorrow|until|unless|if|later|maybe|once i|before|after"
METHOD = (
    r"(?:اقدر|فيني|ممكن|ينفع|بقدر|كيف|ازاي|يصير|عادي|مسموح)(?: انا| لي| اني| بس)? (?:ادفع|دفع|اسدد|احاسب|الدفع|ندفع)"
    r"|(?:عند|وقت) (?:الاستلام|التوصيل)|طرق الدفع|تقبلو\w* (?:كاش|فيزا|بطاقه)|can i pay|pay (?:with|in|by|on)|payment methods?"
)


# A shop card can be stationery or a payment instrument. Use surrounding
# words, and never turn an indirect expression into a shipping instruction.
def indirect(words):
    if matches(
        r"(?:ال)?(?:تغليف\w*|غلاف|الوان)"
        r"|(?:ال)?(?:كرت|كارت|بطاقه) .{0,22}(?:نكتب|كتابه|اهداء|معايده|تهنئه)"
        r"|(?:عندكم|عندكن|بتقبلوا|تقبلون|فيه|في) (?:تمارا|تابي|كاش)"
        r"|(?:تبيع|بتبيع|تعمل|بتعمل|تسو)\w* .{0,36}(?:بالحبه|بالجمله|ببلاش)",
        words,
    ):
        return "clarify", "shop_options"
    if matches(
        r"(?:خلي|خلو|خلوا) .{0,35}(?:شوي|شويه|عجنب|عندكم|عندك|عندكن)"
        r"|(?:لحدي|لما|لين) (?:اكلمكم|اتصل|اديكم|خبركم)",
        words,
    ):
        return "clarify", "wait_request"
    if matches(
        r"(?:انا )?حاسبت(?:كم|كن)?|(?:سويت|عملت) (?:عمليه )?(?:سداد|دفع)"
        r"|(?:خصم|الخصم|نزلت?|انسحب) (?:من |في |علي )?(?:ال)?(?:رصيد|حساب|التطبيق)\w*"
        r"|(?:اشعار|مسج|رساله) .{0,32}(?:خصم|العمليه (?:تمت|نجحت|ناجحه))"
        r"|(?:ال)?(?:حساب|رصيد)\w* .{0,18}(?:بان|خصم|ظهر|انضاف|نزل)\w*",
        words,
    ):
        return "payment", "account_activity"
    if matches(
        r"(?:بني ادم|بني ادمه|واحد حقيقي|حدا? حقيقي|شخص حقيقي)"
        r"|(?:راعي|بتاع|صاحبه|مسول|ماسك) (?:المحل|الدكان|الفرع)"
        r"|(?:واحد|حدا?|شخص|زول) .{0,46}(?:يكلمني|يرد علي|يرد علينا|يمسك الشات)"
        r"|(?:الفرع|المحل|الدكان) .{0,16}(?:عالخط|علي الخط|في الشات)",
        words,
    ):
        return "human", "personal_assistance"
    if not matches(PAY, words) and matches(
        r"(?:بشرني|بشرونا|طمني|طمنوني) (?:عن|علي|عال|ع)\w*"
        r"|(?:بال|في ال|عال)(?:درب|سكه|طريق|طريج)"
        r"|(?:اتحرك|تحرك|خرج|اتحركت|طلعت) من (?:الفرع|المحل|عندك)\w*"
        r"|(?:كم باقي|باقي .{0,14}كم|فاضل كام|قديش باقي|شكثر يبيله)"
        r"|(?:الورد|البوكيه|الطلب|الباقه|الاوردر) .{0,30}(?:جاهز|بتجهز|بيتجهز|عندكن|عندكم|بالمحل|وصل مرحله|علي وصول)\w*",
        words,
    ):
        return "status", "order_progress"
    return None, None


def interpret(text, message, number):
    """Return an intent plus a traceable reason, or defer to the retrieval classifier."""
    words = " ".join(COURTESY.sub(" ", text).split())
    if any(symbol in message for symbol in ("🚫", "❌", "⛔", "🛑", "✋", "❎", "🙅")):
        return "clarify", "stop_symbol"
    # A quote is not an instruction. Do not treat a forwarded imperative as authorization.
    if any(symbol in message for symbol in ('"', "“", "”", "«", "»", "‹", "›")):
        return "clarify", "quoted_text"
    if matches(
        r"(?:ليش|ليه|لماذا|لشو|مالو) .{0,28}(?:ما وصل\w*|تاخر\w*|اتاخ\w*)|(?:اتلغي|انلغي|انشحن|انشحنوا|اترسلت|اترسلو|انبعت|بعثتو|ارسلتو|بعتتو)\w*",
        words,
    ):
        return "status", "delivery_enquiry"
    if matches(
        r"(?:هل|ممكن|فيني|اقدر|بقدر|ينفع|كيف|ازاي) (?:اقدر |اني )?(?:الغي|اكنسل|ارجع|استرد|استرجع|اغير)\w*|(?:can|could|should|would|will) (?:i|you|we) (?:please )?(?:ship|dispatch|send|refund|cancel|change)\b",
        words,
    ):
        return "clarify", "permission_question"
    if matches(STOP, words):
        return "clarify", "hold_or_negation"
    if matches(
        r"photo\w*|pictures?|images?|(?:ال)?صور(?:ه|تين)?|فيديو|لقطه|صوري|تصوير", words
    ):
        return "clarify", "media"
    if matches(
        r"رقم (?:مندوب|المندوب|السائق)|بدي رقم|عنوانكم|ساعات العمل|اوقات الدوام|opening hours|store hours|how much|بكام|بكم|السعر|شكد السعر",
        words,
    ):
        return "clarify", "outside_order"
    if matches(r"بس بعد|عقب ما|اذا ممكن بعدين|لو قدرت|ممكن بعد", words):
        return "clarify", "conditional"
    if matches(METHOD, words):
        return "clarify", "payment_method"
    # "Check if the amount arrived" refers to a receipt. Only a separate
    # delivery imperative should make the conditional an instruction to wait.
    receipt_question = matches(
        r"(?:شوف\w*|تاكد\w*|اتاك\w*|شيك\w*|تقدر\w*|اعرف|قول\w*) .{0,16}(?:لو|اذا|ان) (?:وصل|نزل|انخصم|تم|اتسحب|انضاف|اتحول)\w*",
        words,
    )
    if (
        receipt_question
        and matches(PAY, words)
        and not matches(
            r"(?:ا|ت)?(?:رسل|بعث|بعت|شحن|دز|طرش)\w*|الغ\w*|كنسل\w*|رجع\w*|غير\w*", words
        )
    ):
        return "payment", "receipt_question"
    shipment_cue = matches(
        r"(?:ا|ب|ت|ح|ي)?(?:شحن|رسل|طرش|بعت|بعث|دز|طلع)\w*|وصل(?:و|وا|ها|لي|ه)?|ship|send|dispatch|deliver",
        words,
    )
    if shipment_cue and matches(CONDITION, re.sub(r"\bلحدي? (?:وين|فين)\b", "", words)):
        return "clarify", "conditional"
    intents = [
        name
        for name, pat in (
            ("refund", REFUND),
            ("cancel", CANCEL),
            ("address", ADDRESS),
            ("human", HUMAN),
        )
        if matches(pat, words)
    ]
    if len(intents) > 1:
        return "human", "conflicting_actions"
    if intents:
        return intents[0], "owner_request"
    # English, mixed and regional terms for couriers, card debits and transfer receipts.
    dispatch_text = " ".join(re.sub(rf"\b(?:og\s*)?{number}\b", "", words).split())
    explicit = MESSAGE.fullmatch(dispatch_text)
    if explicit and not re.search(r"[?؟？❓❔]", message):
        # وصلوا can also be a past tense statement. Ask if there is no urgency cue.
        if not explicit["verb"].startswith(("وصل", "طلع")) or matches(NOW, words):
            return "dispatch", "explicit_delivery"
        return "clarify", "ambiguous_tense"
    indirect_intent, cue = indirect(words)
    if indirect_intent is not None:
        return indirect_intent, cue
    if matches(
        r"(?:ال)?(?:قروش|مصاري|مصريات|فلوس|حواله|تحويل|دفعات|فاتوره|ايصال)(?:ي|نا)?",
        words,
    ):
        return "payment", "payment_evidence"
    if matches(PAY, words) and not (
        matches(r"ship|send|dispatch|اشحن\w*|ارسل\w*|رسل\w*", words)
        and not matches(
            r"استلم|خصم|مبلغ|receipt|invoice|proof|bill|link|ايصال|فاتوره|الفاتوره|الايصال",
            words,
        )
    ):
        return "payment", "payment_evidence"
    if matches(WHERE, words) or matches(DRIVER, words):
        return "status", "delivery_enquiry"
    if shipment_cue and re.search("[?؟？❓❔]", message):
        return "clarify", "question"
    return None, None
