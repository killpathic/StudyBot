"use strict";

const form = document.getElementById("ask-form");
const submitBtn = document.getElementById("submit");
const statusEl = document.getElementById("status");
const resultEl = document.getElementById("result");
const answerEl = document.getElementById("answer");
const citationsEl = document.getElementById("citations");
const citationsWrap = document.getElementById("citations-wrap");
const metaEl = document.getElementById("meta");
const scopeEl = document.getElementById("scope");

function setStatus(text, kind) {
  statusEl.textContent = text;
  statusEl.className =
    "text-sm " +
    (kind === "error" ? "text-rose-600" : kind === "ok" ? "text-emerald-600" : "text-slate-500");
}

function applyDirection(lang) {
  const isRtl = lang === "ar";
  answerEl.setAttribute("dir", isRtl ? "rtl" : "ltr");
  answerEl.classList.toggle("text-right", isRtl);
}

function renderCitations(citations) {
  citationsEl.innerHTML = "";
  if (!citations || citations.length === 0) {
    citationsWrap.classList.add("hidden");
    return;
  }
  citationsWrap.classList.remove("hidden");
  for (const c of citations) {
    const li = document.createElement("li");
    li.textContent = `${c.source} — page ${c.page} (score ${Number(c.score).toFixed(2)})`;
    citationsEl.appendChild(li);
  }
}

function renderScope(verdict) {
  if (verdict.in_scope) {
    scopeEl.textContent = `en scope · ${verdict.confidence.toFixed(2)}`;
    scopeEl.className = "rounded-full bg-emerald-100 px-2 py-0.5 text-emerald-700";
  } else {
    scopeEl.textContent = `hors scope · ${verdict.reason}`;
    scopeEl.className = "rounded-full bg-amber-100 px-2 py-0.5 text-amber-800";
  }
}

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  const payload = {
    query: form.query.value.trim(),
    level: form.level.value,
    branch: form.branch.value,
    model: form.model.value,
  };
  if (!payload.query) return;

  submitBtn.disabled = true;
  setStatus("Recherche en cours…");
  resultEl.classList.add("hidden");

  try {
    const resp = await fetch("/ask", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!resp.ok) {
      const err = await resp.json().catch(() => ({ detail: resp.statusText }));
      throw new Error(err.detail || `HTTP ${resp.status}`);
    }
    const data = await resp.json();
    answerEl.textContent = data.answer;
    applyDirection(data.lang);
    metaEl.textContent = `${data.model_used ?? "(refus — pas d'appel LLM)"} · ${data.lang}`;
    renderScope(data.scope_verdict);
    renderCitations(data.citations);
    resultEl.classList.remove("hidden");
    setStatus("OK", "ok");
  } catch (err) {
    setStatus(err.message || "Erreur", "error");
  } finally {
    submitBtn.disabled = false;
  }
});
