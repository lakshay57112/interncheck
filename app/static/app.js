"use strict";

const T = {
  en: {
    title: "Check an internship offer before you pay.",
    lede: "Paste the message, email or offer letter. InternCheck looks for the warning signs of fee scams and shows you the evidence.",
    pasteLabel: "Offer message or email",
    placeholder: "Paste the WhatsApp message, email or offer letter here",
    attach: "Add screenshot or PDF",
    link: "Job post link (optional)",
    try: "Try an example:",
    check: "Check offer",
    checking: "Checking…",
    riskScore: "Risk score",
    listen: "Listen",
    report: "Report this offer",
    reported: "Reported. Other students will see it.",
    why: "Why",
    evidence: "Evidence",
    unchecked: "Couldn't check",
    breakdown: "Score breakdown",
    fine: "What looks fine",
    facts: "What we read from the offer",
    next: "Next steps",
    tabVerify: "Ask them to verify",
    tabComplaint: "Complaint",
    tabWarn: "Warn friends",
    copy: "Copy",
    copied: "Copied",
    footer: "InternCheck shows warning signs, not legal findings. Genuine internships never ask you to pay. Report scams at cybercrime.gov.in or call 1930.",
    level: { high: "High risk", medium: "Medium risk", low: "Low risk" },
    running: "Running checks…",
    done: (n, f) => (f ? `${n} checks done, ${f} found warning signs` : `${n} checks done, no warning signs`),
    simulated: "Simulated",
    noRisk: "No risk points",
    empty: "Paste the offer text, add a screenshot or PDF, or pick a sample.",
    factLabels: { company: "Company", brand: "Brand it claims", fee: "Money asked", pay: "Pay to", stipend: "Stipend", email: "Email", website: "Website", phone: "Phone", interview: "Interview" },
    yes: "Yes", no: "No", notFound: "Not found", perMonth: "/month",
    explainedBy: "Score from fixed rules. Explanation by",
    rulesOnly: "Score and explanation from fixed rules (no AI key set).",
    agents: { intake: "Intake", forensics: "Message forensics", patterns: "Known scam patterns", domain: "Website & email", registry: "Company registration", reputation: "Online reputation", impersonation: "Impersonation", community: "User reports", judge: "Judge", critic: "Critic", actions: "Next steps" },
    reportFail: "Couldn't save the report. Try again in a minute.",
    neverPay: "Never pay to join an internship.",
    wasRight: "Was this result right?",
    thanks: "Thanks, that helps.",
    feedbackFail: "Couldn't save your answer. Try again in a minute.",
  },
  hi: {
    title: "पैसे देने से पहले इंटर्नशिप ऑफ़र जाँचें।",
    lede: "मैसेज, ईमेल या ऑफ़र लेटर पेस्ट करें। InternCheck फीस स्कैम के चेतावनी संकेत ढूँढता है और सबूत दिखाता है।",
    pasteLabel: "ऑफ़र का मैसेज या ईमेल",
    placeholder: "WhatsApp मैसेज, ईमेल या ऑफ़र लेटर यहाँ पेस्ट करें",
    attach: "स्क्रीनशॉट या PDF जोड़ें",
    link: "जॉब पोस्ट का लिंक (वैकल्पिक)",
    try: "उदाहरण आज़माएँ:",
    check: "ऑफ़र जाँचें",
    checking: "जाँच हो रही है…",
    riskScore: "जोखिम स्कोर",
    listen: "सुनें",
    report: "इस ऑफ़र की शिकायत करें",
    reported: "शिकायत दर्ज हुई। दूसरे छात्र इसे देख पाएँगे।",
    why: "क्यों",
    evidence: "सबूत",
    unchecked: "जाँच नहीं हो सकी",
    breakdown: "स्कोर का हिसाब",
    fine: "क्या ठीक लगता है",
    facts: "ऑफ़र से क्या पता चला",
    next: "आगे क्या करें",
    tabVerify: "सत्यापन माँगें",
    tabComplaint: "शिकायत",
    tabWarn: "दोस्तों को बताएँ",
    copy: "कॉपी करें",
    copied: "कॉपी हो गया",
    footer: "InternCheck चेतावनी संकेत दिखाता है, कानूनी फ़ैसला नहीं। असली इंटर्नशिप कभी पैसे नहीं माँगती। शिकायत cybercrime.gov.in पर करें या 1930 पर कॉल करें।",
    level: { high: "ज़्यादा जोखिम", medium: "मध्यम जोखिम", low: "कम जोखिम" },
    running: "जाँच चल रही है…",
    done: (n, f) => (f ? `${n} जाँचें पूरी, ${f} में चेतावनी संकेत` : `${n} जाँचें पूरी, कोई चेतावनी संकेत नहीं`),
    simulated: "डेमो डेटा",
    noRisk: "कोई जोखिम अंक नहीं",
    empty: "ऑफ़र का टेक्स्ट पेस्ट करें, स्क्रीनशॉट या PDF जोड़ें, या कोई सैंपल चुनें।",
    factLabels: { company: "कंपनी", brand: "किस ब्रांड का दावा", fee: "माँगी गई रकम", pay: "भुगतान कहाँ", stipend: "स्टाइपेंड", email: "ईमेल", website: "वेबसाइट", phone: "फ़ोन", interview: "इंटरव्यू" },
    yes: "हाँ", no: "नहीं", notFound: "नहीं मिला", perMonth: "/महीना",
    explainedBy: "स्कोर तय नियमों से। व्याख्या:",
    rulesOnly: "स्कोर और व्याख्या तय नियमों से (AI key सेट नहीं है)।",
    agents: { intake: "ऑफ़र पढ़ना", forensics: "मैसेज की जाँच", patterns: "जाने-पहचाने स्कैम", domain: "वेबसाइट और ईमेल", registry: "कंपनी रजिस्ट्रेशन", reputation: "ऑनलाइन साख", impersonation: "ब्रांड की नकल", community: "यूज़र रिपोर्ट", judge: "स्कोरिंग", critic: "सबूत की जाँच", actions: "आगे के कदम" },
    reportFail: "शिकायत सेव नहीं हो सकी। थोड़ी देर बाद फिर कोशिश करें।",
    neverPay: "इंटर्नशिप के लिए कभी पैसे न दें।",
    wasRight: "क्या यह नतीजा सही था?",
    thanks: "धन्यवाद, इससे मदद मिलेगी।",
    feedbackFail: "जवाब सेव नहीं हो सका। थोड़ी देर बाद फिर कोशिश करें।",
  },
};

const ORDER = ["intake", "forensics", "patterns", "domain", "registry", "reputation", "impersonation", "community", "judge", "critic", "actions"];
const $ = (sel) => document.querySelector(sel);
const state = { lang: localStorage.getItem("interncheck-lang") || "en", sampleId: null, result: null, tab: "verify", steps: {} };

function h(tag, attrs = {}, ...children) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v === null || v === undefined || v === false) continue;
    if (k === "class") el.className = v;
    else if (k === "text") el.textContent = v;
    else if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else el.setAttribute(k, v === true ? "" : v);
  }
  for (const c of children.flat()) {
    if (c === null || c === undefined || c === false) continue;
    el.append(c instanceof Node ? c : document.createTextNode(String(c)));
  }
  return el;
}
const t = (key) => T[state.lang][key] ?? T.en[key];
const safeUrl = (u) => (typeof u === "string" && /^https?:\/\//i.test(u) ? u : null);
const inr = (n) => (n || n === 0 ? "₹" + Number(n).toLocaleString("en-IN") : null);

/* ---------- Language ---------- */
function applyLang() {
  document.documentElement.lang = state.lang;
  document.querySelectorAll("[data-i18n]").forEach((el) => { el.textContent = t(el.dataset.i18n); });
  document.querySelectorAll("[data-i18n-placeholder]").forEach((el) => { el.placeholder = t(el.dataset.i18nPlaceholder); });
  document.querySelectorAll("[data-i18n-title]").forEach((el) => { el.title = t(el.dataset.i18nTitle); });
  document.querySelectorAll(".lang button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.lang === state.lang)));
  Object.entries(state.steps).forEach(([agent, li]) => { li.querySelector(".t-name").textContent = t("agents")[agent] || agent; });
  if (state.result) renderReport(state.result, false);
}
document.querySelectorAll(".lang button").forEach((b) =>
  b.addEventListener("click", () => { state.lang = b.dataset.lang; localStorage.setItem("interncheck-lang", state.lang); applyLang(); }));

/* ---------- Samples & files ---------- */
async function loadSamples() {
  try {
    const res = await fetch("/api/samples");
    const samples = await res.json();
    const wrap = $("#sample-buttons");
    samples.forEach((s) => wrap.append(h("button", {
      type: "button", "data-id": s.id,
      onclick: () => { $("#offer-text").value = s.text; state.sampleId = s.id; $("#offer-text").focus(); },
    }, s.label)));
  } catch { /* samples are optional */ }
}
$("#offer-text").addEventListener("input", () => { state.sampleId = null; });
$("#offer-files").addEventListener("change", (e) => {
  const list = $("#file-list");
  list.replaceChildren(...[...e.target.files].map((f) => h("li", {}, f.name)));
});

/* ---------- Timeline ---------- */
const TRUST = ["NO_FEE_STATED", "INTERVIEW_PROCESS", "OFFICIAL_DOMAIN_VERIFIED", "DOMAIN_OLD", "REG_ACTIVE", "POSITIVE_REVIEWS"];
const riskyFlags = (flags) => (flags || []).filter((f) => !TRUST.includes(f));

function icon(status, flags) {
  if (status === "running") return h("span", { class: "spinner", "aria-label": "running" });
  if (status === "queued") return h("span", { class: "dot", "aria-label": "waiting" });
  if (status === "error" || status === "skipped") return h("span", { class: "dot grey", "aria-label": status });
  return riskyFlags(flags).length
    ? h("span", { class: "dot red", "aria-label": "warning signs found" })
    : h("span", { class: "dot green", "aria-label": "done" });
}

function stepRow(agent) {
  if (state.steps[agent]) return state.steps[agent];
  const li = h("li", { "data-agent": agent },
    h("span", { class: "t-icon" }, icon("queued")),
    h("span", { class: "t-title" }, h("span", { class: "t-name" }, t("agents")[agent] || agent)),
    h("span", { class: "t-msg" }, ""));
  li.dataset.status = "queued";
  state.steps[agent] = li;
  const tl = $("#timeline");
  const after = ORDER.slice(ORDER.indexOf(agent) + 1).map((a) => state.steps[a]).find(Boolean);
  tl.insertBefore(li, after || null);
  return li;
}

function onStep(ev) {
  const li = stepRow(ev.agent);
  li.querySelector(".t-icon").replaceChildren(icon(ev.status, ev.flags));
  li.dataset.status = ev.status;
  li.dataset.risky = String(riskyFlags(ev.flags).length > 0);
  if (ev.message) li.querySelector(".t-msg").textContent = ev.message;
  const title = li.querySelector(".t-title");
  if (ev.simulated && !title.querySelector(".t-tag")) title.append(h("span", { class: "t-tag" }, t("simulated")));
}

/* ---------- Check ---------- */
$("#check-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const text = $("#offer-text").value.trim();
  const url = $("#offer-url").value.trim();
  const files = [...$("#offer-files").files];
  const err = $("#form-error");
  err.hidden = true;
  if (!text && !url && !files.length) { err.textContent = t("empty"); err.hidden = false; return; }

  const fd = new FormData();
  fd.append("text", text); fd.append("url", url); fd.append("lang", state.lang);
  if (state.sampleId) fd.append("sample_id", state.sampleId);
  files.forEach((f) => fd.append("files", f));

  const btn = $("#check-btn");
  btn.disabled = true; btn.textContent = t("checking");
  const progress = $("#progress");
  progress.hidden = false; progress.open = true;
  $("#progress-summary").textContent = t("running");
  $("#timeline").replaceChildren(); $("#notices").replaceChildren();
  state.steps = {}; state.result = null; $("#report").hidden = true;

  try {
    const res = await fetch("/api/check", { method: "POST", body: fd });
    if (!res.ok) {
      const body = await res.json().catch(() => ({}));
      throw new Error(body.detail || `Request failed (${res.status})`);
    }
    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";
    for (;;) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      let idx;
      while ((idx = buffer.indexOf("\n\n")) >= 0) {
        const chunk = buffer.slice(0, idx); buffer = buffer.slice(idx + 2);
        const line = chunk.split("\n").find((l) => l.startsWith("data: "));
        if (line) handleEvent(JSON.parse(line.slice(6)));
      }
    }
  } catch (ex) {
    err.textContent = ex.message; err.hidden = false;
  } finally {
    btn.disabled = false; btn.textContent = t("check");
  }
});

function handleEvent(ev) {
  if (ev.type === "step") onStep(ev);
  else if (ev.type === "progress") { const li = stepRow(ev.agent); li.querySelector(".t-msg").textContent = ev.message; }
  else if (ev.type === "notice") $("#notices").append(h("p", {}, ev.message));
  else if (ev.type === "error") { const err = $("#form-error"); err.textContent = ev.message; err.hidden = false; }
  else if (ev.type === "verdict" && ev.verdict) { state.result = ev; summariseProgress(); renderReport(ev, true); }
}

function summariseProgress() {
  const rows = Object.entries(state.steps).filter(([a]) => !["judge", "critic", "actions"].includes(a)).map(([, li]) => li);
  const flagged = rows.filter((li) => li.dataset.risky === "true").length;
  $("#progress-summary").textContent = t("done")(rows.length, flagged);
  $("#progress").open = false;
}

/* ---------- Report ---------- */
function renderReport(result, fresh) {
  const v = result.verdict, f = result.facts || {};
  const hi = state.lang === "hi";
  const report = $("#report");
  report.hidden = false; report.dataset.level = v.level;
  $("#score-num").textContent = v.score;
  $("#headline").textContent = hi ? v.headline_hi : v.headline_en;
  $("#level-pill").textContent = t("level")[v.level];
  const marker = $("#meter-marker");
  if (fresh) {
    marker.style.transition = "none"; marker.style.left = "0%"; void marker.offsetWidth; marker.style.transition = "";
    requestAnimationFrame(() => { marker.style.left = `${v.score}%`; });
    report.scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth", block: "start" });
    $("#report-btn").disabled = false; $("#report-status").textContent = "";
    $("#feedback").hidden = Boolean(result.simulated); $("#feedback-status").textContent = "";
    document.querySelectorAll("[data-right]").forEach((b) => { b.disabled = false; });
    $("#evidence-details").open = false;
  } else {
    marker.style.left = `${v.score}%`;
  }

  const evidence = (result.results || []).flatMap((r) => r.evidence || []);
  const evIds = new Set(evidence.map((e) => e.id));
  const chips = (ids) => (ids || []).filter((id) => evIds.has(id)).map((id) =>
    h("a", { class: "chip", href: `#ev-${id}`, onclick: (e) => { e.preventDefault(); focusEvidence(id); } }, id));

  // Why: AI/critic explanation in English; signal labels in Hindi mode
  const why = $("#why");
  if (hi) {
    const items = (v.signals.length ? v.signals : v.trust_signals).slice(0, 6);
    why.replaceChildren(...items.map((s) => h("li", {}, s.label_hi, chips(s.evidence_ids))));
    if (v.level !== "low") why.append(h("li", {}, t("neverPay")));
  } else {
    why.replaceChildren(...v.explanation.map((p) => h("li", {}, p.text, chips(p.evidence_ids))));
  }

  const agentName = (a) => t("agents")[a] || a;
  $("#evidence").replaceChildren(...evidence.map((e) => h("li", { id: `ev-${e.id}` },
    h("div", { class: "ev-top" },
      h("span", { class: "ev-id" }, e.id),
      h("span", { class: "ev-title" }, e.title),
      h("span", { class: "ev-agent" }, agentName(e.agent)),
      e.simulated ? h("span", { class: "ev-sim" }, t("simulated")) : null),
    e.detail ? h("p", { class: "ev-detail" }, e.detail) : null,
    e.quote ? h("blockquote", { class: "ev-quote" }, e.quote) : null,
    safeUrl(e.url) ? h("a", { class: "ev-link", href: e.url, target: "_blank", rel: "noopener noreferrer" }, e.url.replace(/^https?:\/\//, "").slice(0, 70)) : null)));

  $("#evidence-count").textContent = `(${evidence.length})`;
  $("#unchecked-wrap").hidden = !v.unchecked.length;
  $("#unchecked").replaceChildren(...v.unchecked.map((u) => h("li", {}, u)));

  const cats = v.categories.filter((c) => c.points > 0);
  $("#bars").replaceChildren(...(cats.length ? cats.map((c) => h("li", {},
    h("div", { class: "bar-label" }, h("span", {}, hi ? c.label_hi : c.label_en), h("b", {}, `+${c.points}`)),
    h("div", { class: "bar-track" }, h("div", { class: "bar-fill", style: `width:${Math.round((c.points / c.max_points) * 100)}%` }))))
    : [h("li", { class: "empty" }, t("noRisk"))]));

  $("#breakdown-wrap").hidden = !cats.length;
  // With no risk signals, "Why" already lists what looks fine, so don't repeat it
  $("#fine-wrap").hidden = !v.trust_signals.length || !v.signals.length;
  $("#fine").replaceChildren(...v.trust_signals.map((s) => h("li", {}, hi ? s.label_hi : s.label_en)));

  const L = t("factLabels");
  const rows = [
    [L.company, f.company_name], [L.brand, f.claimed_brand],
    [L.fee, f.fee_requested ? (inr(f.fee_amount_inr) || t("yes")) + (f.fee_purpose ? ` (${f.fee_purpose})` : "") : t("no")],
    [L.pay, (f.upi_ids || []).join(", ")], [L.stipend, f.stipend_inr ? inr(f.stipend_inr) + t("perMonth") : null],
    [L.email, f.sender_email], [L.website, f.website], [L.phone, (f.phones || []).join(", ")],
    [L.interview, f.interview_mentioned ? t("yes") : t("no")],
  ];
  $("#facts").replaceChildren(...rows.flatMap(([k, val]) => [h("dt", {}, k), h("dd", {}, val || t("notFound"))]));

  renderDraft();
  $("#provider").textContent = v.ai_provider && v.ai_provider !== "rules" ? `${t("explainedBy")} ${v.ai_provider}.` : t("rulesOnly");
}

function focusEvidence(id) {
  const el = document.getElementById(`ev-${id}`);
  if (!el) return;
  $("#evidence-details").open = true;
  el.scrollIntoView({ behavior: "smooth", block: "center" });
  el.classList.remove("flash"); void el.offsetWidth; el.classList.add("flash");
}

/* ---------- Drafts ---------- */
function draftText() {
  const d = state.result?.verdict?.drafts;
  if (!d) return "";
  if (state.tab === "verify") return d.verify_reply;
  if (state.tab === "complaint") return d.complaint;
  return state.lang === "hi" ? d.warning_hi : d.warning_en;
}
function renderDraft() { $("#draft-text").textContent = draftText(); }
document.querySelectorAll(".tabs button").forEach((b) => b.addEventListener("click", () => {
  state.tab = b.dataset.tab;
  document.querySelectorAll(".tabs button").forEach((x) => x.setAttribute("aria-selected", String(x === b)));
  renderDraft();
}));
$("#copy-btn").addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(draftText());
    $("#copy-btn").textContent = t("copied");
    setTimeout(() => { $("#copy-btn").textContent = t("copy"); }, 1600);
  } catch { /* clipboard blocked: text is still selectable */ }
});

/* ---------- Listen & report ---------- */
$("#listen-btn").addEventListener("click", () => {
  const v = state.result?.verdict;
  if (!v || !("speechSynthesis" in window)) return;
  const hi = state.lang === "hi";
  const reasons = v.signals.slice(0, 4).map((s) => (hi ? s.label_hi : s.label_en)).join(". ");
  const text = `${hi ? v.headline_hi : v.headline_en}. ${t("riskScore")} ${v.score}. ${reasons}. ${v.level !== "low" ? t("neverPay") : ""}`;
  speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(text);
  u.lang = hi ? "hi-IN" : "en-IN";
  const voice = speechSynthesis.getVoices().find((x) => x.lang === u.lang);
  if (voice) u.voice = voice;
  speechSynthesis.speak(u);
});

$("#report-btn").addEventListener("click", async () => {
  if (!state.result?.facts) return;
  const btn = $("#report-btn");
  btn.disabled = true;
  try {
    const res = await fetch("/api/report", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ facts: state.result.facts, report_token: state.result.report_token }) });
    if (!res.ok) throw new Error();
    $("#report-status").textContent = t("reported");
  } catch {
    btn.disabled = false;
    $("#report-status").textContent = t("reportFail");
  }
});

document.querySelectorAll("[data-right]").forEach((btn) => btn.addEventListener("click", async () => {
  if (!state.result?.facts) return;
  const all = document.querySelectorAll("[data-right]");
  all.forEach((b) => { b.disabled = true; });
  try {
    const res = await fetch("/api/feedback", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ facts: state.result.facts, report_token: state.result.report_token, was_right: btn.dataset.right === "true" }) });
    if (!res.ok) throw new Error();
    $("#feedback-status").textContent = t("thanks");
  } catch {
    all.forEach((b) => { b.disabled = false; });
    $("#feedback-status").textContent = t("feedbackFail");
  }
}));

applyLang();
loadSamples();
