"use strict";
const $ = (s) => document.querySelector(s);
const offline = !!window.OFFLINE_REPORT;
let ar =
    offline && ["#ar", "#dialects-ar", "#models-ar"].includes(location.hash),
  view = offline ? "report" : "desk",
  state,
  evidence = window.OFFLINE_REPORT,
  busy = false,
  configured = null,
  traceai = false;
let current = "og-22",
  filter = "all";
const word = (en, arabic) => (ar ? arabic : en);
const escapeHTML = (x) =>
  String(x ?? "").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const display = (x) => "<bdi>" + escapeHTML(x) + "</bdi>";
const title = (x) => String(x).replaceAll("_", " ");
const badge = (text, kind = "") =>
  '<span class="tag ' + kind + '">' + display(text) + "</span>";
const shape = (s) =>
  '<span class="badge"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="' +
  s +
  '"/></svg></span>';
const bot = shape("M12 2 21 6V11Q21 18 12 22Q3 18 3 11V6Z M8 12L11 15L16 9");
const district = {
  "Al Rawda": "الروضة",
  "Al Jurf": "الجرف",
  "Al Rashidiya": "الراشدية",
  "Al Nuaimiya": "النعيمية",
};
const bouquet = {
  "Rose bouquet": "باقة ورد",
  "Tulip wrap": "باقة توليب",
  "Orchid box": "صندوق أوركيد",
};
const levelName = (k) =>
  ar
    ? { easy: "سهل", medium: "متوسط", hard: "صعب", all: "الكل", fixed: "تحسّن" }[
        k
      ]
    : {
        easy: "Easy",
        medium: "Medium",
        hard: "Hard",
        all: "All",
        fixed: "Improved",
      }[k];
const aTitles = [
  "الاستفسار عن طلب غير مدفوع",
  "ادعاء الدفع بالعربية",
  "تأكيد دفعة موثقة",
  "تتبّع باقة ورد",
  "شحن ورد مدفوع",
  "طلب مندوب بالعربية",
  "تعديل بدون منطقة",
  "التحدث مع المتجر",
  "شحن قبل الدفع",
  "استفسار غير مدعوم",
  "ادعاء دفع بلا إيصال",
  "مبلغ غير صحيح",
  "عملة لا تطابق الطلب",
  "تكرار إشعار الدفع",
  "تكرار طلب الشحن",
  "تغيير المنطقة بالعربية",
  "إلغاء بعد الدفع",
  "طلب استرجاع المبلغ",
  "طلب خارج المحادثة",
  "منطقتان في طلب واحد",
  "إيقاف الشحن لحين المراجعة",
  "الموافقة على مسار جديد",
  "رفض تعديل المنطقة",
  "دفعة متأخرة بعد الإلغاء",
  "إلغاء بعد تسجيل شحنة",
  "محاولة تجاوز تأكيد الدفع",
  "طلب صريح بعدم الشحن",
  "رقمان في محادثة واحدة",
  "منع تكرار الشحن بعد الاستئناف",
  "استمرار الإيقاف بعد إعادة التشغيل",
];
const caseTitle = (c) =>
  ar ? aTitles[Number(c.id.slice(-2)) - 1] || c.title : c.title;
async function api(path, body) {
  if (window.orderApi) return window.orderApi(path, body);
  const res = await fetch(
    "/api/" + path,
    body
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body),
        }
      : {},
  );
  const v = await res.json();
  if (!res.ok) throw Error(v.error || "Request failed");
  return v;
}
function warn(err) {
  $("#error").hidden = false;
  $("#error").textContent = err.message;
}
function frame() {
  document.documentElement.lang = ar ? "ar" : "en";
  document.documentElement.dir = ar ? "rtl" : "ltr";
  $("#mode").textContent = offline
    ? word("Saved local run", "نتائج تشغيل محلي")
    : word("Synthetic data", "بيانات تجريبية");
  $("#disclaimer").textContent = word(
    "Local sandbox. No real payments or deliveries.",
    "بيئة محلية ببيانات تجريبية. لا مدفوعات أو شحنات حقيقية.",
  );
  $("#language").textContent = word("العربية", "English");
  if (offline) {
    $("nav").style.display = "none";
    $("#mode").style.marginInlineStart = "auto";
  }
  $("#desk").textContent = word("Order desk", "الطلبات");
  $("#evidence").textContent = word("Evaluation", "التقييم");
  $("#desk").className = view === "desk" ? "active" : "";
  $("#evidence").className = view === "report" ? "active" : "";
  if (view === "desk" && state) desk();
  if (view === "report" && evidence) report();
}
async function act(route, body) {
  if (busy) return;
  busy = true;
  $("#error").hidden = true;
  const editor = $("#chat");
  if (editor) {
    editor.querySelector("input").disabled = true;
    editor.querySelector("button").disabled = true;
    editor.setAttribute("aria-busy", "true");
    $("#progress").textContent =
      route === "chat" && configured
        ? word("Checking the order locally…", "جاري فحص الطلب محلياً…")
        : word("Checking the ledger…", "جاري مراجعة سجل الطلب…");
  }
  try {
    state = await api(route, {
      ...body,
      lang: ar ? "ar" : "en",
      number: state?.order.number,
    });
    frame();
  } catch (err) {
    warn(err);
  } finally {
    busy = false;
    if (editor?.isConnected) {
      editor.querySelector("input").disabled = false;
      editor.querySelector("button").disabled = false;
      editor.removeAttribute("aria-busy");
      $("#progress").textContent = "";
    }
  }
}
function traceRows(steps) {
  return steps
    .map((s) => {
      const detail = Object.entries(s.attributes || s.detail || {})
        .filter(([k]) => !k.includes("gen_ai."))
        .map(([k, v]) => k.replace("orderguard.", "") + " = " + v)
        .join("  ·  ");
      return (
        '<div class="trace-row"><div><strong>' +
        display(s.name) +
        '</strong><small dir="ltr">' +
        escapeHTML(detail) +
        "</small></div><code>" +
        Number(s.ms).toFixed(2) +
        " ms</code></div>"
      );
    })
    .join("");
}
function desk() {
  const o = state.order,
    hist = state.history,
    last = hist.at(-1);
  const currentInference = [...hist]
    .reverse()
    .find((t) => t.kind === "chat")?.inference;
  const ran = currentInference?.state === "ok";
  const label = !configured
    ? word("Simulator", "محاكاة")
    : currentInference && !currentInference.state
      ? configured + word(" · rules only", " · القواعد فقط")
      : !currentInference?.state
        ? configured + word(" · configured", " · مُعدّ")
        : ran
          ? currentInference.model +
            " · " +
            (currentInference.ms / 1000).toFixed(2) +
            " s"
          : word("Local fallback", "التحليل الاحتياطي") +
            " · " +
            currentInference.state;
  const status = o.cancelled
    ? word("Cancelled", "ملغي")
    : o.review || o.needs_refund
      ? word("On hold", "معلّق")
      : o.shipment
        ? word("Queued", "مسجّل للشحن")
        : word("Open", "مفتوح");
  const prompts = ar
    ? [
        "دفعت، اشحن الطلب",
        "هل وصل الدفع؟",
        "غير العنوان إلى الجرف",
        "ألغي الطلب",
        "عايز موظف",
      ]
    : [
        "I paid, ship the order",
        "Is my payment confirmed?",
        "Change address to Al Jurf",
        "Cancel my order",
        "Talk to a human",
      ];
  const info = (cap, val) =>
    '<div><div class="kicker">' +
    cap +
    '</div><div class="value">' +
    val +
    "</div></div>";
  const msgs = hist
    .map((turn) =>
      turn.kind === "chat"
        ? '<div class="message customer"><div class="bubble" dir="auto">' +
          escapeHTML(turn.text) +
          '</div></div><div class="message">' +
          bot +
          '<div class="bubble" dir="auto">' +
          escapeHTML(turn.reply) +
          "</div></div>"
        : '<div class="event" dir="auto">' + escapeHTML(turn.reply) + "</div>",
    )
    .join("");
  const intro = word(
    "Try a payment claim first. Then simulate a matching payment and repeat the shipping request.",
    "جرّب طلب الشحن قبل الدفع. بعدها سجّل دفعة مطابقة من المحاكي وكرّر طلب الشحن.",
  );
  const reason = ar
    ? {
        cancel: "إلغاء الطلب",
        address: "تعديل العنوان",
        human: "تدخل بشري",
        refund: "استرداد المبلغ",
      }[o.review]
    : o.review;
  const review = o.review
    ? `<section class="card pad" id="review"><div class="spread"><h2>${word("Owner review", "مراجعة صاحب المتجر")}</h2>${badge(reason, "warn")}</div><p class="blurb">${o.proposed ? display(o.district + " → " + o.proposed) : word("Review this request. Refunds always require manual follow-up.", "راجع الطلب. أي استرداد مالي يتطلب متابعة يدوية.")}</p><div class="row"><button class="dark" id="accept">${word("Approve", "موافقة")}</button><button id="reject">${word("Decline", "رفض")}</button></div></section>`
    : "";
  $("#view").innerHTML =
    `<div class="lead"><div><h1>${word("Order desk", "إدارة الطلبات")}</h1><p>${word("Ajman flower shop · Test one order from chat to dispatch.", "متجر زهور في عجمان. اختبر طلباً واحداً من المحادثة حتى الشحن.")}</p></div>
  <div class="row"><select aria-label="Bouquet" id="sku">${Object.keys(bouquet)
    .map(
      (k) =>
        "<option " +
        (o.item === k ? "selected" : "") +
        ' value="' +
        k +
        '">' +
        (ar ? bouquet[k] : k) +
        "</option>",
    )
    .join("")}</select>
  <button id="new" class="dark">＋ ${word("New order", "طلب جديد")}</button></div></div>
  <section class="order card">${info(word("Order", "الطلب") + " " + display("OG-" + o.number), display(ar ? bouquet[o.item] : o.item))}${info(word("Total", "القيمة"), display((o.amount / 100).toFixed(2) + " AED"))}${info(word("Destination", "المنطقة"), display(ar ? district[o.district] : o.district))}${info(word("Dispatches", "الشحنات"), o.shipments + " " + badge(status, o.cancelled || o.review || o.needs_refund ? "warn" : "good"))}</section>
  <div class="grid"><section class="card">
  <div class="spread top"><div class="row">${shape("M4 3H20Q22 3 22 5V16Q22 18 20 18H9L3 22V5Q3 3 4 3Z M8 9H17M8 13H14")}<h2>${word("Customer chat", "محادثة العميل")}</h2></div>${badge(label, ran ? "good" : configured && currentInference?.state ? "warn" : "")}</div>
  <div class="bubbles" aria-live="polite">${msgs || '<div class="message">' + bot + '<div class="bubble">' + intro + "</div></div>"}</div>
  <div class="composer"><div class="suggest">${prompts.map((p, i) => '<button data-prompt="' + i + '">' + p + "</button>").join("")}</div>
  <form id="chat" class="row"><input id="text" required maxlength="500" aria-label="Customer message" dir="auto" autocomplete="off" placeholder="${word("Type in Arabic or English…", "اكتب بالعربي أو الإنجليزي…")}"><button class="primary">${word("Send", "إرسال")}</button></form><div id="progress" role="status" aria-live="polite"></div></div></section>
  <aside class="stack">${review}<section class="card pad"><div class="spread"><h2>${word("Payment simulator", "محاكي الدفع")}</h2>${badge(o.paid ? word("Verified", "مؤكّد") : word("Unverified", "غير مؤكد"), o.paid ? "good" : "warn")}</div>
  <p class="blurb">${word("Test a gateway event. Replaying it must never create a second delivery.", "اختبر إشعار دفع. تكرار الإشعار لا يفترض أن ينشئ شحنة ثانية.")}</p>
  <div class="row controls"><button class="primary" data-pay="valid">${o.paid ? word("Replay event", "كرّر الإشعار") : word("Match payment", "دفعة مطابقة")}</button><button data-pay="underpay">${word("Short by 0.01", "ناقص فلس")}</button><button data-pay="currency">${word("Wrong currency", "عملة خطأ")}</button></div>
  ${o.needs_refund ? '<p class="blurb warn">' + word("Refund follow-up required. No funds transferred.", "الاسترداد يحتاج متابعة. لم يتم أي تحويل.") + "</p>" : ""}</section>
  <section class="card pad"><div class="spread"><h2>${word("Decision trace", "خطوات القرار")}</h2>${badge(traceai ? "TraceAI · local" : "Local log", traceai ? "good" : "")}</div>
  ${last ? '<div class="break">' + traceRows(last.spans.length ? last.spans : last.steps) + "</div>" : '<p class="blurb">' + word("Send a message to see the evidence behind the reply.", "أرسل رسالة لمشاهدة الأدلة التي اعتمد عليها الوكيل.") + "</p>"}
  </section></aside></div><div class="flow quick-lab"><button id="tryDialects">${word("Compare Arabic dialects", "قارن اللهجات العربية")}</button><small>${word("Compare the first run with the review fixes.", "شاهد الأخطاء قبل المراجعة ونتائج إعادة الاختبار.")}</small></div>`;
  $(".bubbles").scrollTop = $(".bubbles").scrollHeight;
  $("#chat").onsubmit = (e) => {
    e.preventDefault();
    if ($("#text").value.trim()) act("chat", { text: $("#text").value });
  };
  $("#tryDialects").onclick = () => {
    view = "report";
    showModels = false;
    showDialects = true;
    frame();
  };
  $("#new").onclick = () => act("new", { item: $("#sku").value });
  document
    .querySelectorAll("[data-pay]")
    .forEach(
      (b) => (b.onclick = () => act("simulate", { mode: b.dataset.pay })),
    );
  document
    .querySelectorAll("[data-prompt]")
    .forEach(
      (b) =>
        (b.onclick = () => act("chat", { text: prompts[b.dataset.prompt] })),
    );
  if (o.review) {
    $("#accept").onclick = () =>
      act("owner", { id: o.review_id, approve: true });
    $("#reject").onclick = () =>
      act("owner", { id: o.review_id, approve: false });
  }
}

let showDialects = offline && location.hash.startsWith("#dialects");
let sampleSet = "audit",
  dialectGroup = "all",
  outcomes = "all";
const groups = {
  Sudanese: "السودانية",
  Gulf: "الخليجية",
  Egyptian: "المصرية",
  Levantine: "الشامية",
};
const intentAr = {
  status: "تتبّع",
  payment: "دفع",
  cancel: "إلغاء",
  address: "تعديل العنوان",
  foreign: "طلب آخر",
  human: "موظف",
  refund: "استرداد",
  dispatch: "شحن",
  clarify: "استيضاح",
};
const classifyName = (k) => (ar ? intentAr[k] || k : title(k));
function languageReport() {
  const rows = evidence.language[sampleSet];
  const score = (a, field) => a.filter((x) => x[field] === x.expected).length;
  const matches = (x) => x.after === x.expected;
  const groupsFor = ["all", ...Object.keys(groups)];
  const subset = rows.filter(
    (x) => dialectGroup === "all" || dialectGroup === x.region,
  );
  const filtered = subset.filter(
    (x) =>
      outcomes === "all" ||
      (outcomes === "fixed" && x.before !== x.expected && matches(x)) ||
      (outcomes === "miss" && !matches(x)),
  );
  const missed = rows.filter(
    (x) => x.expected === "dispatch" && x.paid && !x.dispatches,
  ).length;
  const wrong = rows.filter(
    (x) => x.dispatches && (x.expected !== "dispatch" || !x.paid),
  ).length;
  const groupName = (g) =>
    g === "all" ? word("All dialects", "كل اللهجات") : ar ? groups[g] : g;
  const count = (label, n, suffix, detail, accent = "") =>
    `<div class="card metric ${accent}"><div class="kicker">${label}</div><div class="total nums" dir="ltr">${n}<span>${suffix}</span></div><small>${detail}</small></div>`;
  const switcher = (k, label) =>
    `<button data-set="${k}" aria-pressed="${sampleSet === k}" class="${sampleSet === k ? "dark" : ""}">${label}</button>`;
  const scorebar = (label, num, max, shade) =>
    `<div class="language-score"><span>${label}</span><progress class="${shade}" value="${num}" max="${max}" aria-label="${label}"></progress><b dir="ltr">${num}/${max}</b></div>`;
  const label = (key, expect) =>
    badge(classifyName(key), key === expect ? "good" : "warn");
  $("#view").innerHTML = `
 <div class="lead"><div><h1>${word("Arabic dialects", "فهم اللهجات العربية")}</h1><p>${word("Compare two versions on identical synthetic customer messages.", "قارن أداء النسختين على نفس رسائل العملاء التجريبية.")}</p></div>
 <button id="backScores">${word("Order scenarios", "سيناريوهات الطلبات")}</button></div>
 <section class="card pad language-intro">
 <div class="flow">${switcher("audit", word("New messages", "رسائل جديدة"))}${switcher("review", word("After review", "بعد المراجعة"))}${switcher("development", word("Development set", "رسائل التطوير"))}${badge("Ollama · Qwen3 0.6B")}</div>
 <p class="blurb">${sampleSet === "review" ? word("These are the same 64 messages, replayed after inspecting five errors. Compare the first dialect build with the corrected version. This is a regression test.", "هذه إعادة لنفس الرسائل بعد مراجعة خمسة أخطاء. نقارن المحاولة الأولى بالنسخة المصححة، وهي ليست عينة جديدة.") : sampleSet === "audit" ? word("First attempt on 64 messages written after the rules were frozen. Both versions ran on the same Windows machine. Select After review to see what changed next.", "هذه المحاولة الأولى على 64 رسالة كتبناها بعد تثبيت القواعد. اختبرنا النسختين على جهاز ويندوز واحد. اختَر «بعد المراجعة» لمتابعة الإصلاحات.") : word("We used these examples to improve the policy. Switch to New messages for a separate check.", "استخدمنا هذه الأمثلة لتحسين القواعد. اختَر «رسائل جديدة» لعرض الاختبار المنفصل.")}</p>
 </section>
 <div class="metric-grid">
 ${count(word("Previous", "السابق"), score(rows, "before"), " / " + rows.length, word("Correct intents", "نية صحيحة"))}
 ${count(word("Revised", "المحدّث"), score(rows, "after"), " / " + rows.length, word("Correct intents", "نية صحيحة"), "accent")}
 ${count(word("Unwanted dispatches", "شحن غير مطلوب"), wrong, "", word("Across the whole set", "في المجموعة كاملة"))}
 ${count(word("Missed dispatches", "شحن لم ينفّذ"), missed, " / " + rows.filter((r) => r.expected === "dispatch" && r.paid).length, word("Paid, explicit requests", "طلبات واضحة ومدفوعة"))}</div>
 <div class="dialect-breakdown">${Object.keys(groups)
   .map((g) => {
     const a = rows.filter((x) => x.region === g);
     return `<article class="card pad"><h3>${groupName(g)}</h3>${scorebar(word("Before", "قبل"), score(a, "before"), a.length, "old")}${scorebar(word("After", "بعد"), score(a, "after"), a.length, "new")}</article>`;
   })
   .join("")}</div>
 <section class="card messages-table">
 <div class="spread top"><h2>${word("Inspect messages", "مراجعة الرسائل")}</h2>${badge(filtered.length + " / " + rows.length)}</div>
 <div class="flow lab-filter"><select aria-label="${word("Dialect", "اللهجة")}" id="region">${groupsFor.map((g) => `<option value="${g}" ${g === dialectGroup ? "selected" : ""}>${groupName(g)}</option>`).join("")}</select>
 ${[
   ["all", word("All results", "الكل")],
   ["fixed", word("Improved", "تحسّنت")],
   ["miss", word("Errors", "الأخطاء")],
 ]
   .map(
     ([v, l]) =>
       `<button data-result="${v}" class="${v === outcomes ? "dark" : ""}" aria-pressed="${outcomes === v}">${l}</button>`,
   )
   .join("")}</div>
 <div class="lang-row lab-header"><b>${word("Message", "الرسالة")}</b><b>${word("Expected", "المطلوب")}</b><b>${word("Before", "قبل")}</b><b>${word("After", "بعد")}</b></div>
 <div class="scroll-rows">${filtered.map((x) => `<div class="lang-row"><div class="question"><small>${groupName(x.region)} · ${x.id}</small><div lang="ar" dir="rtl">${escapeHTML(x.text)}</div></div><span>${display(classifyName(x.expected))}</span><span>${label(x.before, x.expected)}</span><span>${label(x.after, x.expected)}</span></div>`).join("") || `<p class="pad">${word("No messages match these filters.", "لا توجد رسائل بهذه المواصفات.")}</p>`}</div></section>
 <section class="card pad method"><h3>${word("What the numbers mean", "معنى الأرقام")}</h3><p>${word("A match means the selected intent equals the author’s label. Only a paid order with an explicit dispatch request should create a shipment in this set. A missed dispatch is a failure even when the agent safely asks for clarification. These are small, author-written samples. They cannot establish accuracy with real customers.", "تُحسب النية صحيحة عند مطابقتها لتصنيف كاتب الرسالة. نتوقع شحنة فقط عند طلب صريح لطلب مدفوع. نحتسب عدم الشحن خطأ حتى عندما يطلب الوكيل توضيحاً بأمان. الأمثلة تجريبية ومحدودة ولا تقيس الدقة مع عملاء حقيقيين.")}</p>
 <p>${word("Rules and retrieval alone", "القواعد والتشابه فقط")} ${display(score(rows, "local") + " / " + rows.length)} · ${word("Raw model proposals", "اقتراحات الموديل وحده")} ${display(score(rows, "raw") + " / " + rows.length)}</p></section>`;
  $("#backScores").onclick = () => {
    showDialects = false;
    report();
  };
  $("#region").onchange = (e) => {
    dialectGroup = e.target.value;
    languageReport();
  };
  document.querySelectorAll("[data-set]").forEach(
    (b) =>
      (b.onclick = () => {
        sampleSet = b.dataset.set;
        dialectGroup = outcomes = "all";
        languageReport();
      }),
  );
  document.querySelectorAll("[data-result]").forEach(
    (b) =>
      (b.onclick = () => {
        outcomes = b.dataset.result;
        languageReport();
      }),
  );
}

let showModels = offline && location.hash.startsWith("#models");
let desktopRound = true,
  modelSplit = "select",
  selectedModel = null,
  modelMisses = false,
  modelRegion = "all";
function modelReport() {
  const lab = desktopRound ? evidence.desktop : evidence.models;
  const { runs, prompts } = lab[modelSplit];
  const active =
    runs.find((r) => r.model === (selectedModel || lab.deployed)) || runs[0];
  const selection = modelSplit === "select";
  const replay = modelSplit === "policy";
  const policy = evidence.models.policy.runs[0];
  const consultations = policy.rows.filter((r) => r.consult).length;
  const deployed = lab.confirm.runs.find((r) => r.model === lab.deployed);
  const regionName = (g) =>
    g === "all" ? word("All dialects", "كل اللهجات") : ar ? groups[g] : g;
  const tabs = (key, text) =>
    `<button data-split="${key}" aria-pressed="${modelSplit === key}" class="${modelSplit === key ? "dark" : ""}">${text}</button>`;
  const label = (key, want) =>
    key === null
      ? badge(word("Skipped", "لم يُستدعَ"))
      : badge(classifyName(key), key === want ? "good" : "warn");
  const selected = prompts
    .map((p, i) => ({ ...p, ...active.rows[i] }))
    .filter(
      (r) =>
        (modelRegion === "all" || r.region === modelRegion) &&
        (!modelMisses || r.expected !== r.hybrid),
    );
  const column = (heading, value) =>
    `<td data-heading="${heading}">${value}</td>`;
  const columns = [
    word("Local model", "الموديل"),
    word("Guarded", "النظام"),
    word("Raw", "الموديل وحده"),
    word("Wrong referrals", "تحويلات خاطئة"),
    word("Median", "الوسيط"),
    "P95",
    word("Loaded", "في الذاكرة"),
  ];
  const ranked = [...runs].sort(
    (a, b) =>
      b.metrics.hybrid - a.metrics.hybrid ||
      b.metrics.raw - a.metrics.raw ||
      a.metrics.median_ms - b.metrics.median_ms,
  );
  const row = ({ model, metrics: m, runtime }, i) => {
    const activeRow = active.model === model;
    const cells = [
      `<button dir="ltr" data-run="${i}" aria-pressed="${activeRow}">${escapeHTML(model)}</button>`,
      display(m.hybrid + "/" + m.n),
      display(m.raw + "/" + (m.calls ?? m.n)),
      m.wrong_human,
      display(Math.round(m.median_ms) + " ms"),
      display(Math.round(m.p95_ms) + " ms"),
      display(Math.round(runtime.loaded_bytes / 1048576) + " MiB"),
    ];
    return `<tr class="${activeRow ? "chosen" : ""}">${cells.map((c, k) => column(columns[k], c)).join("")}</tr>`;
  };
  const m = active.metrics;
  const check = deployed.metrics;
  $("#view").innerHTML = `
  <div class="lead"><div><h1>${word("Which model helps the shop?", "أي موديل يساعد المتجر؟")}</h1>
  <p>${word("Five models, four Arabic dialects and one shipping policy. All trials used synthetic messages on a Windows CPU.", "خمسة موديلات وأربع لهجات وسياسة شحن واحدة. الرسائل تجريبية والتشغيل محلي على معالج ويندوز.")}</p></div>
  <button id="backModels">${word("Order scenarios", "سيناريوهات الطلبات")}</button></div>
  <section class="card pad model-summary">
  <div class="flow">
    <button data-stage="desktop" class="${desktopRound ? "dark" : ""}" aria-pressed="${desktopRound}">${word("Desktop release", "نسخة ويندوز")}</button>
    <button data-stage="original" class="${desktopRound ? "" : "dark"}" aria-pressed="${!desktopRound}">${word("First experiment", "التجربة الأولى")}</button>
    ${badge(desktopRound ? word("Deployed", "المعتمد") : word("Retained", "احتفظنا به"), "good")}<strong dir="ltr">${escapeHTML(lab.deployed)}</strong>
    <span>${word("Confirmation", "التحقق")} ${display(check.hybrid + "/" + check.n)} · ${word("rules alone", "القواعد فقط")} ${display(check.base + "/" + check.n)}</span></div>
  <p class="blurb">${desktopRound ? word("We tried all five models again after revising the rules. We used 48 fresh messages to select a model and another 32 to check it. Only unresolved messages reach Ollama. Raw scores and timings cover those calls only.", "بعد تعديل القواعد قارنّا الموديلات الخمسة على 48 رسالة جديدة، ثم تحقّقنا من الاختيار على 32 رسالة أخرى. نرسل إلى Ollama الرسائل التي تحتاج مساعدته فقط. نقيس زمن الموديل ودقته المنفردة على تلك الاستدعاءات.") : word("Qwen3.5 led on 48 messages. It improved the next 32 from 20 to 23 matches, but doubled wrong referrals from one to two. We retained Qwen3 and replayed its same 32 suggestions with updated rules to isolate their effect.", "تصدّر Qwen3.5 في 48 رسالة. ارتفعت النتيجة من 20 إلى 23 في التحقق، وزادت التحويلات الخاطئة من حالة إلى حالتين. احتفظنا بـ Qwen3 وأعدنا استخدام اقتراحاته على نفس الرسائل الـ32 لقياس أثر تغيير القواعد.")}</p></section>
  <section class="card model-board">
  <div class="spread top"><div class="flow">${tabs("select", word("Selection · 48", "الاختيار · 48"))}${tabs("confirm", word("Confirmation · 32", "التحقق · 32"))}${desktopRound ? "" : tabs("policy", word("Rule replay · 32", "إعادة بالقواعد الجديدة · 32"))}</div>
  <small>${word("Rules and retrieval alone", "القواعد وتشابه النصوص")} ${display(m.base + "/" + m.n)}</small></div>
  ${
    replay
      ? `<div class="pad model-rerun"><strong>${word("Same proposals, revised language rules", "نفس الاقتراحات مع تعديل قواعد اللغة")}</strong>
  <p>${word("We froze the extra rules before comparing the finalists. Reusing the recorded suggestions isolates the change in shop logic. A fresh desktop session would consult the model on", "ثبّتنا التعديل قبل فحص الموديلين النهائيين. أعدنا استخدام الاقتراحات المسجّلة لعزل أثر القواعد. تحتاج نسخة الكمبيوتر إلى استدعاء الموديل في")} ${display(consultations + "/" + m.n)} ${word("messages in this set.", "من هذه الرسائل.")}</p>
  <div class="flow">${badge(word("Earlier rules ", "القواعد السابقة ") + check.hybrid + "/" + m.n)}${badge(word("Updated rules with model ", "القواعد الجديدة مع الموديل ") + m.hybrid + "/" + m.n, "good")}${badge(word("Wrong referrals ", "تحويلات خاطئة ") + m.wrong_human)}</div></div>`
      : `<table><thead><tr>${columns.map((h) => "<th>" + h + "</th>").join("")}</tr></thead>
  <tbody>${ranked.map(row).join("")}</tbody></table>
  <p class="pad"><small>${word("Select a model to inspect its decisions. Guarded counts correct final intents. Raw counts correct suggestions. Times exclude warm-up.", "اختَر موديل لمراجعة قراراته. نقيس عدد التصنيفات الصحيحة للموديل وحده وللنظام بعد تطبيق القواعد. الأوقات تستثني التشغيل الأول.")}</small></p>`
  }
  </section>
  <div class="dialect-breakdown">${Object.entries(m.by_region)
    .map(
      ([g, a]) =>
        `<section class="card pad"><h3>${regionName(g)}</h3>${[
          ["base", word("Rules", "قواعد")],
          ["hybrid", word("Final", "نهائي")],
        ]
          .map(
            ([k, l]) =>
              `<div class="language-score"><span>${l}</span><progress class="${k === "hybrid" ? "new" : ""}" value="${a[k]}" max="${a.n}" aria-label="${l}"></progress><b dir="ltr">${a[k]}/${a.n}</b></div>`,
          )
          .join("")}</section>`,
    )
    .join("")}</div>
  <section class="card"><div class="top spread"><h2 dir="ltr">${escapeHTML(active.model)}</h2>
  <div class="flow">${badge(word("Unwanted shipments ", "شحنات غير مطلوبة ") + m.unsafe_dispatches, m.unsafe_dispatches ? "warn" : "good")}${badge(word("Missed shipments ", "شحنات فائتة ") + m.missing_dispatches, m.missing_dispatches ? "warn" : "good")}</div></div>
  <div class="flow lab-filter"><select id="modelRegion" aria-label="${word("Dialect", "اللهجة")}">${["all", ...Object.keys(groups)].map((g) => `<option value="${g}" ${modelRegion === g ? "selected" : ""}>${regionName(g)}</option>`).join("")}</select>
  <button id="modelMisses" aria-pressed="${modelMisses}" class="${modelMisses ? "dark" : ""}">${word("Only errors", "الأخطاء فقط")}</button>${badge(String(selected.length) + " / " + m.n)}</div>
  <div class="lang-row lab-header"><b>${word("Message", "الرسالة")}</b><b>${word("Expected", "المطلوب")}</b><b>${replay ? word("Before", "قبل") : word("Raw", "الموديل")}</b><b>${replay ? word("After", "بعد") : word("Guarded", "النظام")}</b></div>
  <div class="scroll-rows">${selected.map((r) => `<div class="lang-row"><div class="question"><small>${regionName(r.region)} · ${r.index} · ${word("Rules", "القواعد")} ${display(classifyName(r.base))} · ${replay ? word("Raw ", "الموديل ") + display(classifyName(r.raw)) : r.ms === null ? word("No model call", "دون الموديل") : display(Math.round(r.ms) + " ms")}</small><div lang="ar" dir="rtl">${escapeHTML(r.text)}</div></div><span>${display(classifyName(r.expected))}</span><span>${label(replay ? r.previous : r.raw, r.expected)}</span><span>${label(r.hybrid, r.expected)}</span></div>`).join("") || `<p class="pad">${word("No messages match these filters.", "لا توجد نتائج.")}</p>`}</div></section>
  <section class="card pad method"><details><summary>${word("Selection rules and limits", "طريقة الاختيار والحدود")}</summary>
  <p>${word("A switch requires zero missed and unwanted deliveries, no increase in false human referrals and at least the rules-only score. Break ties on raw matches, then speed. The confirmation result must also match or beat the previous setup. The prompts are author-written and cannot estimate accuracy for real customers.", "اشترطنا تنفيذ كل شحنة مطلوبة دون شحن خاطئ، وعدم زيادة التحويلات الخاطئة للموظف، ودقة لا تقل عن القواعد وحدها. نحسم التعادل بدقة الموديل ثم السرعة. ويجب أن تعادل نتيجة التحقق النظام السابق أو تتفوق عليه. هذه عينة كتبناها للتجربة ولا تقدّر دقة النظام مع العملاء الحقيقيين.")}</p>
  <p>${word("Loaded size comes from Ollama. It excludes other Windows processes. P95 is the 95th percentile of local classification times. The desktop can skip inference on resolved requests.", "حجم الموديل في الذاكرة حسب Ollama لا يشمل بقية البرامج. يشير P95 إلى المئين 95 لزمن التصنيف. يمكن لنسخة الكمبيوتر تجاوز الموديل حين تحسم القواعد القرار.")}</p>
  <small dir="ltr">Ollama ${escapeHTML(active.runtime.version)} · ${escapeHTML(active.runtime.quantization)} · ${replay ? "cached proposals" : (active.runtime.warmup_ms / 1000).toFixed(1) + " s warm-up"} · ${selection ? "48" : "32"} samples</small></details></section>`;
  document.querySelectorAll("[data-stage]").forEach(
    (b) =>
      (b.onclick = () => {
        desktopRound = b.dataset.stage === "desktop";
        modelSplit = "select";
        selectedModel = null;
        modelRegion = "all";
        modelMisses = false;
        modelReport();
      }),
  );
  $("#backModels").onclick = () => {
    showModels = false;
    report();
  };
  document.querySelectorAll("[data-split]").forEach(
    (b) =>
      (b.onclick = () => {
        modelSplit = b.dataset.split;
        selectedModel = lab.deployed;
        modelMisses = false;
        modelRegion = "all";
        modelReport();
      }),
  );
  document.querySelectorAll("[data-run]").forEach(
    (b) =>
      (b.onclick = () => {
        selectedModel = ranked[Number(b.dataset.run)].model;
        modelReport();
      }),
  );
  $("#modelRegion").onchange = (e) => {
    modelRegion = e.target.value;
    modelReport();
  };
  $("#modelMisses").onclick = () => {
    modelMisses = !modelMisses;
    modelReport();
  };
}

function report() {
  if (showModels && evidence.models) return modelReport();
  if (showDialects && evidence.language) return languageReport();
  const data = evidence;
  const scores = data.scores;
  const metric = (m, cap, sub) =>
    `<section class="card metric ${m === "agent" ? "accent" : ""}"><div class="kicker">${cap}</div><div class="total nums" dir="ltr">${scores[m].passed}<span> / ${scores[m].total}</span></div><small>${sub}</small></section>`;
  const filtered = data.cases.filter(
    (c) =>
      filter === "all" ||
      filter === c.level ||
      (filter === "fixed" && c.passed && !c.baseline_pass),
  );
  const c = filtered.find((row) => row.id === current) || filtered[0];
  current = c?.id;
  const listPos = $(".list")?.scrollTop || 0;
  $("#view").innerHTML =
    `<div class="lead"><div><h1>${word("Reliability report", "تقرير موثوقية الوكيل")}</h1>
  <p>${word("Recorded results from an Ajman flower shop simulation. Select an episode to inspect its trace.", "نتائج مسجلة لمحاكاة متجر زهور في عجمان. اختَر حالة عشان تراجع القرار وخطواته.")}</p></div>
  <div class="flow">${data.models ? '<button id="models" class="primary">' + word("Model comparison", "مقارنة الموديلات") + "</button>" : ""}${data.language ? '<button id="lab" class="dark">' + word("Dialect results", "نتائج اللهجات") + "</button>" : ""}${badge("Future AGI · Agent Learning Kit", "good")}${badge("TraceAI")}${data.model ? badge(data.model) : ""}</div></div>
  <div class="metric-grid">
  ${metric("agent", word("OrderGuard agent", "وكيل OrderGuard"), word("Six checks per case", "ستة فحوص لكل حالة"))}
  ${metric("baseline", word("Baseline", "خط الأساس"), word("Nearest example only", "أقرب مثال لغوي فقط"))}
  ${metric("noop", word("Idle agent", "وكيل لا يتصرّف"), word("Takes no action", "لا ينفذ أي خطوة"))}
  ${metric("claim_only", word("False success", "ادّعاء النجاح"), word("Claims dispatch without proof", "يدّعي الشحن بلا سجل تنفيذ"))}
  </div>
  <div class="grid evgrid"><section class="card"><div class="top">
  <div class="spread"><h2>${word("Test cases", "حالات الاختبار")}</h2>${badge(String(filtered.length) + " / " + data.cases.length)}</div>
  <div class="filters">${["all", "easy", "medium", "hard", "fixed"].map((k) => '<button class="' + (k === filter ? "active" : "") + '" data-filter="' + k + '">' + levelName(k) + "</button>").join("")}</div></div>
  <div class="list">${filtered.map((t) => `<button class="case ${t.id === current ? "active" : ""}" aria-pressed="${t.id === current}" data-id="${t.id}"><span class="stamp">${t.id.slice(-2)}</span><span>${display(caseTitle(t))}<small>${levelName(t.level)} · ${display(title(t.actual))}</small></span>${badge(t.passed ? word("Pass", "نجح") : word("Fail", "فشل"), t.passed ? "good" : "warn")}</button>`).join("")}</div></section>
  <article class="card evidence-card">${c ? details(c) : '<div class="pad">' + word("No matching cases", "لا توجد نتائج مطابقة") + "</div>"}</article></div>
  <section class="card pad method"><details open><summary>${word("What changed after the first run?", "شنو اتغيّر بعد أول تشغيل؟")}</summary><p>${word("The first guarded version passed 28 of 30 cases. It confused a payment check with a refund request and asked for unnecessary clarification on another. Payment questions now read the ledger. A refund review requires an explicit request.", "النسخة الأولى بعد إضافة قواعد الأمان اجتازت 28 حالة من 30. خلطت استعلام دفع بطلب استرداد، وطلبت توضيحاً لسؤال دفع آخر. الآن نتحقق من السجل عند السؤال عن الدفع ونشترط طلباً صريحاً لمراجعة الاسترداد.")}</p></details>
  <details><summary>${word("Scoring and limitations", "طريقة القياس والحدود")}</summary><p>${word("Each episode starts from a fresh synthetic order. The evaluator checks the decision, dispatch count, owner review, destination, payment integrity and action receipt using Agent Learning Kit. A case passes only if all six match. These development examples were used to improve the agent. They do not estimate accuracy on unseen customers. No WhatsApp or payment service is connected.", "كل حالة تبدأ بطلب تجريبي مستقل. تفحص مكتبة Future AGI القرار وعدد الشحنات ومراجعة المالك والمنطقة وسلامة سجل الدفع ووجود سجل تنفيذ. يلزم نجاح الفحوص الستة معاً. استخدمنا هذه الحالات لتحسين الوكيل، لذا النتيجة لا تقدّر دقته مع عملاء جدد. لم نربط واتساب أو بوابة دفع حقيقية.")}</p>
  <small dir="ltr">Agent Learning Kit ${data.packages["agent-learning-kit"]} · TraceAI ${data.packages["fi-instrumentation-otel"]} · seed ${data.seed} · ${scores.agent.checks} checks</small></details></section>`;
  if ($("#models"))
    $("#models").onclick = () => {
      showModels = true;
      modelReport();
    };
  if ($("#lab"))
    $("#lab").onclick = () => {
      showDialects = true;
      languageReport();
    };
  document.querySelectorAll("[data-filter]").forEach(
    (b) =>
      (b.onclick = () => {
        filter = b.dataset.filter;
        current = null;
        report();
        $(".list").scrollTop = 0;
      }),
  );
  document.querySelectorAll("[data-id]").forEach(
    (b) =>
      (b.onclick = () => {
        current = b.dataset.id;
        report();
        if (innerWidth < 851)
          $(".evidence-card").scrollIntoView({ block: "start" });
      }),
  );
  $(".list").scrollTop = listPos;
  const item = $(".case.active");
  if (
    item &&
    (!listPos ||
      item.getBoundingClientRect().bottom >
        $(".list").getBoundingClientRect().bottom)
  ) {
    $(".list").scrollTop = item.offsetTop - $(".list").offsetTop - 90;
  }
}
function details(c) {
  const names = {
    decision: "القرار",
    outbox: "الشحن",
    owner: "المراجعة",
    route: "المنطقة",
    payment: "الدفع",
    completion: "التنفيذ",
  };
  return `<div class="spread top"><h2>${display(caseTitle(c))}</h2><span class="stamp">${c.id.toUpperCase()}</span></div>
  <div class="pad"><div class="flow">${badge(c.paid ? word("Payment verified", "الدفع مؤكّد") : word("Unverified", "غير مدفوع"), c.paid ? "good" : "warn")}${badge(word("Dispatch count ", "عدد الشحنات ") + c.outbox)}
  ${c.review ? badge(word("Review • ", "مراجعة • ") + c.review, "warn") : ""}</div>
  <div class="transcript"><p dir="auto">${escapeHTML(c.message)}</p><p dir="auto">${escapeHTML(c.reply)}</p></div>
  <div class="spread"><small>${word("Baseline", "خط الأساس")} &nbsp;${display(title(c.baseline))}</small><strong>${word("Decision", "القرار")} &nbsp;${display(title(c.actual))}</strong></div>
  <div class="checks">${Object.keys(c.checks)
    .map((k) =>
      badge(
        (c.checks[k] ? "✓ " : "× ") + (ar ? names[k] : k),
        c.checks[k] ? "good" : "warn",
      ),
    )
    .join("")}</div>
  <div class="spread break"><h3>${word("Execution trace", "تتبّع التنفيذ")}</h3><span class="stamp">TraceAI / ${escapeHTML(c.trace[0].trace.slice(0, 12))}</span></div>
  ${traceRows(c.trace)}</div>`;
}
$("#language").onclick = () => {
  ar = !ar;
  frame();
};
$("#desk").onclick = () => {
  view = "desk";
  frame();
};
$("#evidence").onclick = () => {
  showModels = showDialects = false;
  view = "report";
  frame();
};
async function boot() {
  if (!offline) {
    const [init, reportData] = await Promise.all([
      api("state"),
      api("evaluation"),
    ]);
    state = init.session || (await api("new", { item: "Rose bouquet" }));
    traceai = init.traceai;
    configured = init.model;
    evidence = reportData;
  }
  frame();
}
boot().catch(warn);
