/* =====================================================
   InfoGuide — Application front (vanilla JS, sans build)
   ===================================================== */
"use strict";
const API = location.protocol.startsWith("http") ? "" : "http://127.0.0.1:8000";
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const LS = { get(k, d) { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } },
             set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch {} },
             del(k) { try { localStorage.removeItem(k); } catch {} } };

/* ---------------- Icônes (style Lucide) ---------------- */
const P = {
  chat:'<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>',
  compass:'<circle cx="12" cy="12" r="10"/><polygon points="16.24 7.76 14.12 14.12 7.76 16.24 9.88 9.88 16.24 7.76"/>',
  scale:'<path d="M12 3v18M7 21h10M5 7h14M12 3l-1 1M5 7l-3 7c0 1.7 1.3 3 3 3s3-1.3 3-3zM19 7l-3 7c0 1.7 1.3 3 3 3s3-1.3 3-3z"/>',
  book:'<path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20V3H6.5A2.5 2.5 0 0 0 4 5.5z"/><path d="M4 19.5A2.5 2.5 0 0 0 6.5 22H20v-5"/>',
  chart:'<path d="M3 3v18h18"/><path d="m7 15 4-4 3 3 5-6"/>',
  moon:'<path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/>',
  sun:'<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M6.34 17.66l-1.41 1.41M19.07 4.93l-1.41 1.41"/>',
  x:'<path d="M18 6 6 18M6 6l12 12"/>', plus:'<path d="M12 5v14M5 12h14"/>',
  search:'<circle cx="11" cy="11" r="7"/><path d="m21 21-4.3-4.3"/>', menu:'<path d="M4 6h16M4 12h16M4 18h16"/>',
  share:'<circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><path d="m8.6 13.5 6.8 4M15.4 6.5l-6.8 4"/>',
  printer:'<path d="M6 9V2h12v7"/><path d="M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2"/><rect x="6" y="14" width="12" height="8"/>',
  download:'<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><path d="m7 10 5 5 5-5M12 15V3"/>',
  image:'<rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="9" cy="9" r="2"/><path d="m21 15-5-5L5 21"/>',
  clip:'<path d="m21.44 11.05-9.19 9.19a6 6 0 0 1-8.49-8.49l9.19-9.19a4 4 0 0 1 5.66 5.66l-9.2 9.19a2 2 0 0 1-2.83-2.83l8.49-8.48"/>',
  mic:'<rect x="9" y="2" width="6" height="12" rx="3"/><path d="M19 10v2a7 7 0 0 1-14 0v-2M12 19v3"/>',
  send:'<path d="M5 12h14M13 6l6 6-6 6"/>', stop:'<rect x="6" y="6" width="12" height="12" rx="2" fill="currentColor"/>',
  copy:'<rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>',
  volume:'<path d="M11 5 6 9H2v6h4l5 4z"/><path d="M15.54 8.46a5 5 0 0 1 0 7.07M19.07 4.93a10 10 0 0 1 0 14.14"/>',
  refresh:'<path d="M3 12a9 9 0 0 1 15-6.7L21 8M21 3v5h-5M21 12a9 9 0 0 1-15 6.7L3 16M3 21v-5h5"/>',
  up:'<path d="M7 10v12M15 5.88 14 10h5.83a2 2 0 0 1 1.92 2.56l-2.33 8A2 2 0 0 1 17.5 22H4a2 2 0 0 1-2-2v-8a2 2 0 0 1 2-2h2.76a2 2 0 0 0 1.79-1.11L12 2a3.13 3.13 0 0 1 3 3.88Z"/>',
  down:'<path d="M17 14V2M9 18.12 10 14H4.17a2 2 0 0 1-1.92-2.56l2.33-8A2 2 0 0 1 6.5 2H20a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2h-2.76a2 2 0 0 0-1.79 1.11L12 22a3.13 3.13 0 0 1-3-3.88Z"/>',
  pin:'<path d="M12 17v5M9 10.76a2 2 0 0 1-1.11 1.79l-1.78.9A2 2 0 0 0 5 15.24V17h14v-1.76a2 2 0 0 0-1.11-1.79l-1.78-.9A2 2 0 0 1 15 10.76V7a1 1 0 0 1 1-1 2 2 0 0 0 0-4H8a2 2 0 0 0 0 4 1 1 0 0 1 1 1z"/>',
  edit:'<path d="M12 20h9M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4z"/>',
  trash:'<path d="M3 6h18M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>',
  logout:'<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4M16 17l5-5-5-5M21 12H9"/>',
  upload:'<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M17 8l-5-5-5 5M12 3v12"/>',
  arrow:'<path d="M7 17 17 7M7 7h10v10"/>', check:'<path d="M20 6 9 17l-5-5"/>',
  cloud:'<path d="M17.5 19H9a7 7 0 1 1 6.71-9h1.79a4.5 4.5 0 1 1 0 9Z"/>',
  corner:'<path d="m15 10 5 5-5 5"/><path d="M4 4v7a4 4 0 0 0 4 4h12"/>',
  play:'<polygon points="6 3 20 12 6 21 6 3"/>', back:'<path d="M19 12H5M11 18l-6-6 6-6"/>',
};
const ic = n => `<i data-i="${n}"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${P[n] || ""}</svg></i>`;
function hydrateIcons(root = document) {
  $$("i[data-i]", root).forEach(el => { if (!el.firstChild) el.outerHTML = ic(el.dataset.i); });
}

/* ---------------- Utilitaires ---------------- */
const esc = s => String(s ?? "").replace(/[&<>"']/g, m => ({ "&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;" }[m]));
const uid = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 7);
const hhmm = t => new Date(t).toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" });
function md(text) {
  if (window.marked && window.DOMPurify) return DOMPurify.sanitize(marked.parse(text || "", { breaks: true, gfm: true }));
  return esc(text).replace(/\n/g, "<br>");
}
let toastT;
function toast(msg) { const t = $("#toast"); t.textContent = msg; t.classList.add("show"); clearTimeout(toastT); toastT = setTimeout(() => t.classList.remove("show"), 2800); }
function relTime(ts) {
  const d = (Date.now() - ts) / 1000;
  if (d < 60) return "à l'instant"; if (d < 3600) return Math.floor(d / 60) + " min";
  if (d < 86400) return hhmm(ts);
  return new Date(ts).toLocaleDateString("fr-FR", { day: "numeric", month: "short" });
}

async function api(path, opts = {}) {
  const headers = { ...(opts.headers || {}) };
  if (state.token) headers.Authorization = "Bearer " + state.token;
  if (opts.json !== undefined) { headers["Content-Type"] = "application/json"; opts.body = JSON.stringify(opts.json); }
  const res = await fetch(API + path, { ...opts, headers });
  if (!res.ok) {
    let msg = `Erreur ${res.status}`;
    try { const j = await res.json(); msg = typeof j.detail === "string" ? j.detail : msg; } catch {}
    if (res.status === 401 && state.token && path !== "/auth/login") { logout(true); }
    throw new Error(msg);
  }
  return opts.raw ? res : res.json();
}

/* =====================================================
   ÉTAT
   ===================================================== */
const state = {
  theme: LS.get("ig.theme", matchMedia("(prefers-color-scheme: light)").matches ? "light" : "dark"),
  lang: LS.get("ig.lang", "auto"),
  token: LS.get("ig.token", null),
  user: null,
  convs: [],
  current: null,
  view: "chat",
  streaming: false,
  controller: null,
  pendingImage: null,   // {full, thumb}
  shared: null,
};
const cur = () => state.convs.find(c => c.id === state.current);

/* ---------------- Persistance des conversations ---------------- */
const saveTimers = {};
function persist(c) {
  if (state.shared) return;
  if (state.user) {
    clearTimeout(saveTimers[c.id]);
    saveTimers[c.id] = setTimeout(() => api(`/conversations/${c.id}`, { method: "PUT", json: c }).catch(() => toast("⚠️ Sauvegarde cloud impossible")), 500);
  } else {
    LS.set("ig.convs", state.convs.filter(x => x.msgs.length));
  }
}
async function loadConversations() {
  if (state.user) {
    try { state.convs = (await api("/conversations")).conversations; }
    catch { state.convs = []; }
  } else state.convs = LS.get("ig.convs", []);
  state.current = null;
}
function newConv(title = "Nouvelle discussion") {
  const empty = state.convs.find(c => !c.msgs.length);
  if (empty) { state.current = empty.id; empty.title = title; return empty; }
  const c = { id: uid(), title, msgs: [], pinned: false, updated: Date.now() };
  state.convs.unshift(c); state.current = c.id; return c;
}
function removeConv(id) {
  state.convs = state.convs.filter(c => c.id !== id);
  if (state.user) api(`/conversations/${id}`, { method: "DELETE" }).catch(() => {});
  else LS.set("ig.convs", state.convs.filter(x => x.msgs.length));
  if (state.current === id) state.current = null;
}

/* =====================================================
   HISTORIQUE (sidebar)
   ===================================================== */
function groupOf(c) {
  if (c.pinned) return "📌 Épinglées";
  const d = new Date(c.updated), now = new Date();
  const day = 86400000, start = new Date(now.getFullYear(), now.getMonth(), now.getDate()).getTime();
  if (d >= start) return "Aujourd'hui";
  if (d >= start - day) return "Hier";
  if (d >= start - 7 * day) return "7 derniers jours";
  if (d >= start - 30 * day) return "30 derniers jours";
  return "Plus ancien";
}
const convIcon = c => c.mode === "compare" ? "⚖️" : c.mode === "quiz" ? "🧭" : c.msgs.some(m => m.image) ? "🖼️" : "💬";

function renderHistory() {
  const q = $("#searchConv").value.trim().toLowerCase();
  const list = state.convs.filter(c => c.msgs.length && (!q || c.title.toLowerCase().includes(q) ||
    c.msgs.some(m => (m.content || "").toLowerCase().includes(q))));
  list.sort((a, b) => (b.pinned - a.pinned) || (b.updated - a.updated));
  const box = $("#convs");
  if (!list.length) {
    box.innerHTML = q ? `<div class="hist-empty"><span class="big">🔍</span>Aucun résultat pour « ${esc(q)} »</div>`
      : `<div class="hist-empty"><span class="big">🗂️</span>Ton historique apparaîtra ici.<br>Commence par poser une question !</div>`;
    return;
  }
  let html = "", lastG = "";
  list.forEach((c, i) => {
    const g = groupOf(c);
    if (g !== lastG) { html += `<div class="hist-group">${g}</div>`; lastG = g; }
    const last = [...c.msgs].reverse().find(m => m.role === "assistant" && m.content) || c.msgs[c.msgs.length - 1];
    const snippet = (last?.content || "").replace(/[#*_`>|\-\n]+/g, " ").trim().slice(0, 70);
    html += `<div class="conv ${c.id === state.current ? "active" : ""}" data-id="${c.id}" style="animation-delay:${Math.min(i, 12) * 25}ms">
      <div class="conv-ic">${convIcon(c)}</div>
      <div class="conv-txt"><div class="conv-t">${esc(c.title)}</div><div class="conv-s">${esc(snippet)}</div></div>
      <span class="conv-time">${relTime(c.updated)}</span>
      <div class="conv-acts">
        <button data-a="pin" title="${c.pinned ? "Désépingler" : "Épingler"}">${ic("pin")}</button>
        <button data-a="rename" title="Renommer">${ic("edit")}</button>
        <button data-a="del" class="danger" title="Supprimer">${ic("trash")}</button>
      </div></div>`;
  });
  box.innerHTML = html;
  $$(".conv", box).forEach(el => {
    const c = state.convs.find(x => x.id === el.dataset.id);
    el.onclick = () => { if (state.streaming) return; state.current = c.id; setView("chat"); renderChat(); renderHistory(); closeHist(); };
    $$(".conv-acts button", el).forEach(b => b.onclick = async e => {
      e.stopPropagation();
      if (b.dataset.a === "pin") { c.pinned = !c.pinned; persist(c); renderHistory(); }
      if (b.dataset.a === "rename") {
        const t = await promptModal("Renommer la discussion", c.title);
        if (t) { c.title = t.slice(0, 80); persist(c); renderHistory(); updateTitle(); }
      }
      if (b.dataset.a === "del") { removeConv(c.id); renderHistory(); if (state.view === "chat") renderChat(); toast("🗑️ Discussion supprimée"); }
    });
  });
}

function renderHistFoot() {
  const f = $("#histFoot");
  if (state.user) {
    f.innerHTML = `<div class="user-card"><span class="avatar-sm on">${esc(state.user.name[0].toUpperCase())}</span>
      <div style="flex:1;min-width:0"><b>${esc(state.user.name)}</b><small>${state.user.is_admin ? "👑 Admin · " : ""}☁️ Historique synchronisé</small></div>
      <button class="icon-btn" id="logoutBtn" title="Se déconnecter">${ic("logout")}</button></div>`;
    $("#logoutBtn").onclick = () => logout();
  } else {
    f.innerHTML = `<div class="guest-card"><b>Mode invité</b>Ton historique reste sur ce navigateur. Crée un compte pour le retrouver partout.
      <button class="btn-primary" id="loginCta">Se connecter</button></div>`;
    $("#loginCta").onclick = () => openAuth("login");
  }
  const av = $("#userAvatar");
  av.textContent = state.user ? state.user.name[0].toUpperCase() : "?";
  av.classList.toggle("on", !!state.user);
  document.body.classList.toggle("is-admin", !!state.user?.is_admin);
}

/* =====================================================
   VUES
   ===================================================== */
const VIEW_META = {
  chat:    ["Nouvelle discussion", "Pose ta question, je cherche dans les documents officiels"],
  quiz:    ["Quiz d'orientation", "7 questions pour découvrir la spécialité faite pour toi"],
  compare: ["Comparateur", "Compare les établissements côte à côte"],
  docs:    ["Base de connaissances", "Les documents qui alimentent InfoGuide"],
  admin:   ["Tableau de bord", "Usage, qualité et évaluation du RAG"],
};
function setView(v) {
  state.view = v;
  $$(".view").forEach(el => el.classList.toggle("active", el.id === "view-" + v));
  $$(".rail-btn[data-view]").forEach(b => b.classList.toggle("active", b.dataset.view === v));
  document.body.className = document.body.className.replace(/\bview-\w+/g, "").trim() + " view-" + v;
  document.body.classList.toggle("is-admin", !!state.user?.is_admin);
  updateTitle();
  if (v === "quiz" && !quiz.started) renderQuizIntro();
  if (v === "compare") renderCompare();
  if (v === "docs") renderDocs();
  if (v === "admin") renderAdmin();
}
function updateTitle() {
  const [t, s] = VIEW_META[state.view];
  const c = cur();
  $("#viewTitle").textContent = state.view === "chat" && c && c.msgs.length ? c.title : t;
  $("#viewSub").textContent = state.view === "chat" && c && c.msgs.length
    ? `${c.msgs.filter(m => m.role === "user").length} question(s) · ${state.user ? "synchronisée ☁️" : "sauvegardée localement"}` : s;
}

/* =====================================================
   CHAT
   ===================================================== */
const STARTERS = [
  { em: "📚", t: "Quelles matières vais-je étudier ?", d: "Programme du cycle ingénieur" },
  { em: "🏫", t: "Quelles universités en Tunisie ?", d: "Public, privé, spécialités" },
  { em: "💼", t: "Quels sont les débouchés ?", d: "Métiers et perspectives" },
  { em: "🐍", t: "Quels langages de programmation apprendre ?", d: "Par où commencer" },
];

function renderWelcome() {
  const box = $("#chatInner");
  box.innerHTML = `<div class="welcome">
    <div class="hero">
      <div>
        <div class="eyebrow"><b>IA · RAG</b> Basé sur des documents officiels</div>
        <h1>Trouve <em>ta voie</em><br>en informatique.</h1>
        <p>Matières, universités tunisiennes, débouchés : demande-moi tout. Je réponds avec mes sources, en français, en anglais, en arabe… ou en derja 😉</p>
        <div class="hero-cta">
          <button class="btn-primary" data-go="quiz">${ic("compass")} Faire le quiz d'orientation</button>
          <button class="btn-ghost" data-go="compare">${ic("scale")} Comparer des écoles</button>
        </div>
      </div>
      <div class="hero-art">
        <div class="photo"><img src="${API}/assets/hero.png" alt="Carte des parcours : bac, prépa ou licence, école d’ingénieurs ou master, métiers" onerror="this.remove()"></div>
        <div class="float f1"><span>🤔</span> « Quelle filière choisir ? »</div>
        <div class="float f2"><span>🏫</span> 7 établissements</div>
        <div class="float f3"><span>📄</span> Réponses sourcées</div>
        <div class="float orbf"><div class="orb small"></div></div>
      </div>
    </div>
    <div class="section-label">Commence par une question</div>
    <div class="bento">
      <button class="tile feature" data-go="quiz" style="animation-delay:0ms"><span class="arrow">${ic("arrow")}</span>
        <span class="em">🧭</span><b>Quiz d'orientation</b><small>7 questions, un profil, des spécialités et des écoles recommandées.</small></button>
      ${STARTERS.slice(0, 2).map((s, i) => tile(s, i + 1)).join("")}
      ${STARTERS.slice(2).map((s, i) => tile(s, i + 3)).join("")}
      <button class="tile feature" data-go="compare" style="animation-delay:250ms"><span class="arrow">${ic("arrow")}</span>
        <span class="em">⚖️</span><b>Comparateur d'écoles</b><small>Choisis 2 à 4 établissements et obtiens un tableau comparatif.</small></button>
    </div></div>`;
  $$("[data-go]", box).forEach(b => b.onclick = () => setView(b.dataset.go));
  $$("[data-q]", box).forEach(b => b.onclick = () => send(b.dataset.q));
  function tile(s, i) { return `<button class="tile" data-q="${esc(s.t)}" style="animation-delay:${i * 50}ms"><span class="em">${s.em}</span><b>${esc(s.t)}</b><small>${esc(s.d)}</small></button>`; }
}

function renderChat() {
  const c = state.shared || cur();
  updateTitle();
  if (!c || !c.msgs.length) return renderWelcome();
  const box = $("#chatInner"); box.innerHTML = "";
  c.msgs.forEach((m, i) => box.appendChild(msgEl(m, i, i === c.msgs.length - 1)));
  scrollDown(true);
}

function msgEl(m, i, isLast) {
  const el = document.createElement("div");
  el.dataset.i = i;
  if (m.role === "user") {
    el.className = "msg user";
    el.innerHTML = `<div class="content"><div class="bubble" dir="auto">${m.image ? `<img src="${m.image}" alt="image jointe">` : ""}${esc(m.content)}</div>
      ${state.shared ? "" : `<div class="msg-actions"><span>${hhmm(m.time)}</span>
        <button class="act" data-a="copy" title="Copier">${ic("copy")}</button>
        <button class="act" data-a="edit" title="Modifier et renvoyer">${ic("edit")}</button></div>`}</div>`;
  } else {
    el.className = "msg bot";
    el.innerHTML = `<div class="orb xs"></div><div class="content">
      <div class="bot-name">InfoGuide <span class="tag"></span></div>
      <div class="answer" dir="auto"></div><div class="sources"></div><div class="msg-actions"></div><div class="fu-box"></div></div>`;
    fillBot(el, m, false, isLast);
  }
  $$(".msg-actions .act", el).forEach(b => b.onclick = () => action(b.dataset.a, i, b));
  return el;
}

function fillBot(el, m, live = false, isLast = false) {
  const ans = $(".answer", el), orb = $(".orb", el);
  orb.classList.toggle("thinking", live);
  $(".tag", el).textContent = m.mode === "compare" ? "Comparateur" : m.vision ? "Vision" : "";
  $(".tag", el).hidden = !$(".tag", el).textContent;
  if (m.error) ans.innerHTML = `<p class="err">⚠️ ${esc(m.error)}</p>`;
  else if (!m.content) ans.innerHTML = `<div class="typing"><span class="dots"><i></i><i></i><i></i></span> ${m.sources?.length ? "Je rédige ma réponse…" : "Je cherche dans les documents…"}</div>`;
  else { ans.innerHTML = md(m.content); if (!live) addCodeCopy(ans); }
  ans.classList.toggle("streaming", live && !!m.content);

  $(".sources", el).innerHTML = (m.sources || []).filter(s => s.user_doc).map((s, k) => `
    <a class="src" href="${API}/documents/${encodeURIComponent(s.source)}${state.token ? "?t=" + state.token : ""}#page=${s.page}" target="_blank" rel="noopener">
      <b>${k + 1}</b>${esc(s.source.replace(/\.pdf$/i, ""))} · p.${s.page}<span class="tip">${esc(s.extrait || "")}</span></a>`).join("");

  const acts = $(".msg-actions", el), fu = $(".fu-box", el);
  if (live || state.shared) { acts.innerHTML = state.shared && m.time ? `<span>${hhmm(m.time)}</span>` : ""; fu.innerHTML = ""; return; }
  acts.innerHTML = `<span>${hhmm(m.time)}${m.duration ? ` · ${m.duration}s` : ""}</span><span class="sep"></span>
    <button class="act" data-a="copy" title="Copier">${ic("copy")}</button>
    <button class="act" data-a="speak" title="Lire à voix haute">${ic("volume")}</button>
    <button class="act" data-a="regen" title="Régénérer">${ic("refresh")}</button>
    <button class="act ${m.rating === 1 ? "on" : ""}" data-a="up" title="Utile">${ic("up")}</button>
    <button class="act ${m.rating === -1 ? "on" : ""}" data-a="down" title="Pas utile">${ic("down")}</button>`;
  $$(".act", acts).forEach(b => b.onclick = () => action(b.dataset.a, +el.dataset.i, b));
  fu.innerHTML = isLast && m.followups?.length ? `<div class="followups"><span class="lbl">Pour aller plus loin</span>
    ${m.followups.map((f, k) => `<button class="fu" style="animation-delay:${k * 80}ms">${ic("corner")}${esc(f)}</button>`).join("")}</div>` : "";
  $$(".fu", fu).forEach(b => b.onclick = () => send(b.textContent.trim()));
}

function addCodeCopy(root) {
  $$("pre", root).forEach(pre => {
    const b = document.createElement("button"); b.className = "cp"; b.textContent = "Copier";
    b.onclick = () => { navigator.clipboard.writeText($("code", pre)?.innerText || pre.innerText); b.textContent = "✓ Copié"; setTimeout(() => b.textContent = "Copier", 1500); };
    pre.appendChild(b);
  });
}
function scrollDown(force) {
  const ch = $("#chat");
  if (force || ch.scrollHeight - ch.scrollTop - ch.clientHeight < 180) ch.scrollTop = ch.scrollHeight;
}

/* ---------------- Envoi ---------------- */
async function send(text, opts = {}) {
  text = (text ?? $("#input").value).trim();
  if (!text || state.streaming || state.shared) return;
  if (state.view !== "chat") setView("chat");
  let c = cur();
  if (!c || opts.fresh) c = newConv();
  if (!c.msgs.length) { c.title = opts.title || (text.length > 52 ? text.slice(0, 52) + "…" : text); if (opts.mode) c.mode = opts.mode; }
  const um = { role: "user", content: text, time: Date.now() };
  if (opts.mode) { um.mode = opts.mode; um.items = opts.items; }
  if (state.pendingImage) { um.image = state.pendingImage.thumb; um.imageFull = state.pendingImage.full; clearImage(); }
  c.msgs.push(um);
  $("#input").value = ""; autoGrow(); updateSend();
  await ask(c);
}

async function ask(c) {
  const um = c.msgs[c.msgs.length - 1];
  const history = c.msgs.slice(0, -1).filter(m => !m.error && m.content).map(m => ({ role: m.role, content: m.content }));
  const bot = { role: "assistant", content: "", sources: [], time: Date.now(), mode: um.mode, vision: !!um.imageFull };
  c.msgs.push(bot); c.updated = Date.now();
  renderChat(); renderHistory();
  const el = $("#chatInner").lastElementChild;

  state.streaming = true; updateSend();
  state.controller = new AbortController();
  let raf = 0;
  const paint = () => { if (raf) return; raf = requestAnimationFrame(() => { raf = 0; fillBot(el, bot, true); scrollDown(); }); };
  try {
    const body = { question: um.content, history, lang: state.lang, mode: um.mode || "chat", items: um.items || [] };
    if (um.imageFull) body.image = um.imageFull;
    const res = await api("/ask/stream", { method: "POST", json: body, signal: state.controller.signal, raw: true });
    const reader = res.body.getReader(), dec = new TextDecoder();
    let buf = "";
    for (;;) {
      const { value, done } = await reader.read();
      if (done) break;
      buf += dec.decode(value, { stream: true });
      const lines = buf.split("\n"); buf = lines.pop();
      for (const line of lines) {
        if (!line.trim()) continue;
        const ev = JSON.parse(line);
        if (ev.type === "sources") bot.sources = ev.sources;
        else if (ev.type === "token") bot.content += ev.content;
        else if (ev.type === "error") bot.error = ev.content;
        else if (ev.type === "meta") { bot.duration = ev.duration; fillBot(el, bot, false, true); }
        else if (ev.type === "followups") bot.followups = ev.items;
        if (ev.type === "sources" || ev.type === "token") paint();
      }
    }
  } catch (e) {
    if (e.name === "AbortError") bot.content += bot.content ? "\n\n*⏹️ Génération arrêtée.*" : "*⏹️ Génération arrêtée.*";
    else bot.error = /fetch|NetworkError|Failed/i.test(e.message) ? "Serveur injoignable. Lance : uvicorn back.backend:app --reload" : e.message;
  }
  delete um.imageFull;  // on ne garde que la miniature dans l'historique
  state.streaming = false; state.controller = null; updateSend();
  c.updated = Date.now(); persist(c);
  fillBot(el, bot, false, true); scrollDown(); renderHistory(); updateTitle();
}

/* ---------------- Actions sur un message ---------------- */
function action(a, i, btn) {
  const c = state.shared || cur(); const m = c.msgs[i];
  if (a === "copy") { navigator.clipboard.writeText(m.content); toast("📋 Copié"); }
  if (a === "speak") speak(m.content, btn);
  if (state.streaming) return;
  if (a === "regen") { c.msgs.splice(i); if (c.msgs.length) ask(c); else renderChat(); }
  if (a === "edit") { $("#input").value = m.content; c.msgs.splice(i); persist(c); renderChat(); autoGrow(); updateSend(); $("#input").focus(); }
  if (a === "up" || a === "down") {
    const r = a === "up" ? 1 : -1;
    m.rating = m.rating === r ? 0 : r; persist(c);
    fillBot(btn.closest(".msg"), m, false, i === c.msgs.length - 1);
    if (m.rating) {
      api("/feedback", { method: "POST", json: { question: c.msgs[i - 1]?.content || "", answer: m.content, rating: r } }).catch(() => {});
      toast(r === 1 ? "Merci ! 💙" : "Merci, je vais m'améliorer 🙏");
    }
  }
}
function speak(text, btn) {
  if (!("speechSynthesis" in window)) return toast("Synthèse vocale non supportée");
  if (speechSynthesis.speaking) { speechSynthesis.cancel(); $$(".act.on[data-a=speak]").forEach(b => b.classList.remove("on")); return; }
  const u = new SpeechSynthesisUtterance(text.replace(/[#*_`>|]/g, " "));
  u.lang = /[؀-ۿ]/.test(text) ? "ar-SA" : state.lang === "en" ? "en-US" : "fr-FR";
  u.onend = () => btn.classList.remove("on");
  btn.classList.add("on"); speechSynthesis.speak(u);
}

/* ---------------- Composer ---------------- */
const input = $("#input");
function autoGrow() { input.style.height = "auto"; input.style.height = Math.min(input.scrollHeight, 200) + "px"; }
function updateSend() {
  const b = $("#sendBtn");
  if (state.streaming) { b.disabled = false; b.classList.add("stop"); b.innerHTML = ic("stop"); b.title = "Arrêter"; }
  else { b.classList.remove("stop"); b.innerHTML = ic("send"); b.title = "Envoyer"; b.disabled = !input.value.trim(); }
}
input.addEventListener("input", () => { autoGrow(); updateSend(); });
input.addEventListener("keydown", e => { if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); send(); } });
input.addEventListener("paste", e => { const f = [...(e.clipboardData?.files || [])].find(f => f.type.startsWith("image/")); if (f) { e.preventDefault(); attachImage(f); } });
$("#sendBtn").onclick = () => state.streaming ? state.controller?.abort() : send();

/* Image (vision) */
$("#imgBtn").onclick = () => $("#imgInput").click();
$("#imgInput").onchange = e => { if (e.target.files[0]) attachImage(e.target.files[0]); e.target.value = ""; };
function resize(img, max, q) {
  const s = Math.min(1, max / Math.max(img.width, img.height));
  const cv = document.createElement("canvas"); cv.width = Math.round(img.width * s); cv.height = Math.round(img.height * s);
  cv.getContext("2d").drawImage(img, 0, 0, cv.width, cv.height);
  return cv.toDataURL("image/jpeg", q);
}
function attachImage(file) {
  if (!file.type.startsWith("image/")) return toast("Choisis une image");
  const img = new Image();
  img.onload = () => {
    state.pendingImage = { full: resize(img, 1280, .85), thumb: resize(img, 360, .7) };
    URL.revokeObjectURL(img.src);
    const p = $("#imgPreview"); p.hidden = false;
    p.innerHTML = `<div class="thumb"><img src="${state.pendingImage.thumb}" alt=""><button title="Retirer">✕</button></div>`;
    $("button", p).onclick = clearImage;
    if (!input.value) input.value = "Analyse cette image et conseille-moi pour mon orientation.";
    autoGrow(); updateSend(); input.focus();
  };
  img.src = URL.createObjectURL(file);
}
function clearImage() { state.pendingImage = null; $("#imgPreview").hidden = true; $("#imgPreview").innerHTML = ""; }

/* PDF → base */
$("#pdfUpBtn").onclick = () => $("#pdfInput").click();
$("#pdfInput").onchange = e => { if (e.target.files[0]) uploadPdf(e.target.files[0]); e.target.value = ""; };
async function uploadPdf(file) {
  if (!/\.pdf$/i.test(file.name)) return toast("Seuls les PDF sont acceptés");
  toast(`⏳ Indexation de ${file.name}…`);
  try {
    const j = await api(`/upload?filename=${encodeURIComponent(file.name)}`, { method: "POST", body: file });
    toast(`✅ ${j.name} ajouté (${j.chunks} extraits)`);
    if (state.view === "docs") renderDocs();
  } catch (e) { toast("❌ " + e.message); }
}

/* Dictée vocale */
const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
let rec = null;
$("#micBtn").onclick = () => {
  if (!SR) return toast("Dictée non supportée (utilise Chrome ou Edge)");
  if (rec) return rec.stop();
  rec = new SR();
  rec.lang = { en: "en-US", ar: "ar-TN", tn: "ar-TN" }[state.lang] || "fr-FR";
  rec.interimResults = true;
  const base = input.value ? input.value + " " : "";
  rec.onresult = e => { input.value = base + [...e.results].map(r => r[0].transcript).join(""); autoGrow(); updateSend(); };
  rec.onend = () => { rec = null; $("#micBtn").classList.remove("rec"); };
  rec.onerror = () => toast("Micro indisponible");
  rec.start(); $("#micBtn").classList.add("rec"); toast("🎤 Je t'écoute…");
};

/* ---------------- Export & partage ---------------- */
$("#mdBtn").onclick = () => {
  const c = state.shared || cur(); if (!c?.msgs.length) return toast("Rien à exporter");
  let out = `# ${c.title}\n\n_Exporté depuis InfoGuide le ${new Date().toLocaleString("fr-FR")}_\n\n`;
  c.msgs.forEach(m => {
    out += m.role === "user" ? `### 🧑‍🎓 Toi\n${m.content}\n\n` : `### 🤖 InfoGuide\n${m.content || m.error || ""}\n\n`;
    const us = (m.sources || []).filter(s => s.user_doc);
    if (us.length) out += `> D'après tes documents : ${us.map(s => `${s.source} p.${s.page}`).join(" · ")}\n\n`;
  });
  download(out, `InfoGuide - ${safeName(c.title)}.md`, "text/markdown");
  toast("⬇️ Exporté en Markdown");
};
$("#pdfBtn").onclick = () => {
  const c = state.shared || cur(); if (!c?.msgs.length) return toast("Rien à exporter");
  $("#printArea").innerHTML = `<div class="ph"><div class="lg"></div><div><h1>${esc(c.title)}</h1>
    <small>InfoGuide · ${new Date().toLocaleString("fr-FR")}</small></div></div>` +
    c.msgs.map(m => `<div class="pm ${m.role === "user" ? "user" : ""}"><div class="who">${m.role === "user" ? "Toi" : "InfoGuide"}</div>
      <div class="answer">${m.role === "user" ? esc(m.content) : md(m.content || m.error || "")}</div>
      ${(m.sources || []).some(s => s.user_doc) ? `<div class="psrc">D'après tes documents : ${m.sources.filter(s => s.user_doc).map(s => esc(`${s.source} p.${s.page}`)).join(" · ")}</div>` : ""}</div>`).join("") +
    `<div class="pf">Généré par InfoGuide — assistant d'orientation en ingénierie informatique</div>`;
  toast("🖨️ Choisis « Enregistrer en PDF »");
  setTimeout(() => window.print(), 300);
};
$("#shareBtn").onclick = async () => {
  const c = cur(); if (!c?.msgs.length) return toast("Rien à partager");
  try {
    const msgs = c.msgs.map(({ imageFull, ...m }) => m);
    const j = await api("/share", { method: "POST", json: { title: c.title, msgs } });
    const url = location.origin + j.url;
    await navigator.clipboard.writeText(url).catch(() => {});
    toast("🔗 Lien copié : " + url);
  } catch (e) { toast("❌ " + e.message); }
};
const safeName = t => t.replace(/[^\p{L}\p{N} _-]/gu, "").trim().slice(0, 40) || "discussion";
function download(text, name, type) {
  const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([text], { type })); a.download = name; a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 2000);
}

/* =====================================================
   QUIZ D'ORIENTATION
   ===================================================== */
const QUIZ = [
  { q: "Qu'est-ce qui te fait vibrer le plus ?", o: [["🎨","Créer des applis et des sites"],["📊","Faire parler les données"],["🛡️","Protéger des systèmes"],["🤖","Comprendre et créer de l'IA"],["🌐","Faire tourner réseaux et serveurs"]] },
  { q: "Ta relation avec les maths ?", o: [["😍","J'adore, c'est mon terrain"],["🙂","Ça va, sans plus"],["😬","Pas trop mon truc"]] },
  { q: "Tu préfères travailler…", o: [["🎧","Seul(e), concentré(e)"],["🤝","En équipe"],["🗣️","Au contact des clients"],["🚀","En mode start-up, vite et fort"]] },
  { q: "Ton point fort ?", o: [["💡","La créativité"],["🧩","La logique"],["📋","L'organisation"],["🔍","La curiosité"]] },
  { q: "Ta section au bac ?", o: [["➗","Mathématiques"],["🧪","Sciences expérimentales"],["💻","Sciences informatiques"],["⚙️","Technique"],["📈","Économie & gestion"]] },
  { q: "Établissement public ou privé ?", o: [["🏛️","Public"],["🏢","Privé"],["🤷","Peu importe"]] },
  { q: "Où te vois-tu dans 5 ans ?", o: [["🇹🇳","En Tunisie, dans une grande entreprise"],["✈️","À l'étranger"],["🏠","Freelance / télétravail"],["🦄","À la tête de ma start-up"]] },
];
const quiz = { started: false, step: 0, answers: {} };

function renderQuizIntro() {
  $("#quizPage").innerHTML = `<div class="quiz-shell">
    <div class="result-hero"><div class="orb"></div><small>Quiz d'orientation</small>
      <h2>Quelle spécialité est faite pour toi ?</h2>
      <p>7 questions rapides. InfoGuide analyse ton profil et te propose des spécialités, des établissements tunisiens et un plan d'action.</p>
      <div style="margin-top:22px"><button class="btn-primary" id="qStart">${ic("play")} Commencer · 2 min</button></div></div></div>`;
  $("#qStart").onclick = () => { Object.assign(quiz, { started: true, step: 0, answers: {} }); renderQuizStep(); };
}
function renderQuizStep() {
  const s = QUIZ[quiz.step], chosen = quiz.answers[s.q];
  $("#quizPage").innerHTML = `<div class="quiz-shell">
    <div class="progress"><div style="width:${(quiz.step / QUIZ.length) * 100}%"></div></div>
    <div class="q-step">Question ${quiz.step + 1} / ${QUIZ.length}</div>
    <div class="q-title">${esc(s.q)}</div>
    <div class="q-opts">${s.o.map(([e, t], k) => `<button class="q-opt ${chosen === t ? "sel" : ""}" style="animation-delay:${k * 50}ms" data-v="${esc(t)}"><span>${e}</span>${esc(t)}</button>`).join("")}</div>
    <div class="q-nav"><button class="btn-ghost" id="qBack" ${quiz.step ? "" : "hidden"}>${ic("back")} Précédent</button><span></span></div></div>`;
  requestAnimationFrame(() => $(".progress div").style.width = `${((quiz.step + .5) / QUIZ.length) * 100}%`);
  $$(".q-opt").forEach(b => b.onclick = () => {
    quiz.answers[s.q] = b.dataset.v; b.classList.add("sel");
    setTimeout(() => { if (++quiz.step < QUIZ.length) renderQuizStep(); else submitQuiz(); }, 220);
  });
  const back = $("#qBack"); if (back) back.onclick = () => { quiz.step--; renderQuizStep(); };
}
async function submitQuiz() {
  $("#quizPage").innerHTML = `<div class="loading-big"><div class="orb thinking"></div><b>J'analyse ton profil…</b><p>Je croise tes réponses avec les documents officiels.</p></div>`;
  try {
    const r = await api("/quiz", { method: "POST", json: { answers: quiz.answers, lang: state.lang === "auto" ? "fr" : state.lang } });
    renderQuizResult(r);
  } catch (e) {
    $("#quizPage").innerHTML = `<div class="locked"><div class="orb"></div><h3>Oups…</h3><p>${esc(e.message)}</p><button class="btn-primary" id="qRetry">Réessayer</button></div>`;
    $("#qRetry").onclick = submitQuiz;
  }
}
function renderQuizResult(r) {
  quiz.result = r;
  const L = a => Array.isArray(a) ? a : [];
  $("#quizPage").innerHTML = `<div>
    <div class="result-hero"><div class="orb"></div><small>Ton profil</small><h2>${esc(r.profil || "Ton profil")}</h2><p>${esc(r.resume || "")}</p></div>
    <div class="grid2">
      <div class="card"><h4>🎯 Spécialités recommandées</h4>${L(r.specialites).map(s => `
        <div class="bar-row"><div class="top">${esc(s.nom)}<span>${+s.score || 0}%</span></div><div class="bar"><div data-w="${+s.score || 0}"></div></div><small>${esc(s.pourquoi || "")}</small></div>`).join("") || '<p class="muted">—</p>'}</div>
      <div class="card"><h4>🏫 Établissements pour toi</h4>${L(r.universites).map((u, k) => `
        <div class="uni"><span class="n">${k + 1}</span><div><b>${esc(u.nom)}</b><small>${esc(u.pourquoi || "")}</small></div></div>`).join("") || '<p class="muted">—</p>'}</div>
    </div>
    <div class="grid3" style="margin-top:16px">
      <div class="card"><h4>💼 Métiers</h4><div class="pills">${L(r.metiers).map(m => `<span class="pill">${esc(m)}</span>`).join("")}</div></div>
      <div class="card"><h4>🧠 À développer</h4><div class="pills">${L(r.competences).map(m => `<span class="pill">${esc(m)}</span>`).join("")}</div></div>
      <div class="card"><h4>✅ Plan d'action</h4><ul class="checks">${L(r.conseils).map(m => `<li>${esc(m)}</li>`).join("")}</ul></div>
    </div>
    <div style="display:flex;gap:10px;justify-content:center;margin-top:24px;flex-wrap:wrap">
      <button class="btn-primary" id="qChat">${ic("chat")} En discuter avec InfoGuide</button>
      <button class="btn-ghost" id="qAgain">${ic("refresh")} Refaire le quiz</button></div></div>`;
  setTimeout(() => $$(".bar div[data-w]").forEach(b => b.style.width = b.dataset.w + "%"), 80);
  $("#qAgain").onclick = () => { Object.assign(quiz, { step: 0, answers: {} }); renderQuizStep(); };
  $("#qChat").onclick = () => {
    const spe = L(r.specialites).map(s => `${s.nom} (${s.score}%)`).join(", ");
    send(`Mon quiz d'orientation me décrit comme « ${r.profil} ». Spécialités conseillées : ${spe}. ` +
         `Mes réponses : ${Object.values(quiz.answers).join(" / ")}. Explique-moi comment me lancer concrètement.`,
         { fresh: true, title: `Quiz · ${r.profil}`, mode: "quiz" });
  };
}

/* =====================================================
   COMPARATEUR
   ===================================================== */
const cmp = { list: null, sel: [] };
const MONO_COLORS = ["#3b82f6", "#8b5cf6", "#ff7a3d", "#14b8a6", "#f43f5e", "#eab308", "#06b6d4", "#22c55e"];
const shortName = n => n.replace(/\(.*?\)/g, "").split(/\s+[–-]\s+/)[0].replace(/^(Université|University|Institut)\s+(de\s+la\s+|de\s+l'|de\s+|des\s+)?/i, "").replace(/\s+(University|Université)$/i, "").trim() || n;
const initials = n => { const w = shortName(n).split(/[\s-]+/).filter(x => x && !/^(de|la|el|du|des|et)$/i.test(x) || /^El$/.test(x));
  return (w.length > 1 ? w.map(x => x[0]).join("") : (w[0] || n).slice(0, 2)).slice(0, 3).toUpperCase(); };
async function renderCompare() {
  const page = $("#comparePage");
  if (!cmp.list) {
    page.innerHTML = `<div class="loading-big"><div class="orb thinking"></div><b>Chargement des établissements…</b></div>`;
    try { cmp.list = (await api("/universities")).universities; } catch { cmp.list = []; }
  }
  page.innerHTML = `<div>
    <div class="page-head"><div><h2>Compare les <em>établissements</em></h2><p>Sélectionne 2 à 4 écoles. InfoGuide construit un tableau comparatif à partir des documents, puis te donne son conseil.</p></div></div>
    <div class="uni-grid">${cmp.list.map((u, k) => `<button class="uni-card ${cmp.sel.includes(u) ? "sel" : ""}" data-u="${esc(u)}">
      <span class="chk">✓</span><div class="mono" style="background:${MONO_COLORS[k % MONO_COLORS.length]}">${esc(initials(u))}</div><b>${esc(u)}</b></button>`).join("")}</div>
    <div class="add-uni"><input class="field-input" id="cmpAdd" placeholder="Autre établissement (ex : INSAT, ENSI, SUP'COM)…"><button class="btn-ghost" id="cmpAddBtn">${ic("plus")} Ajouter</button></div>
    <div class="compare-bar"><div class="chosen">${cmp.sel.length ? cmp.sel.map(s => `<span class="pill">${esc(s)}</span>`).join("") : "Aucun établissement sélectionné"}</div>
      <button class="btn-primary" id="cmpGo" ${cmp.sel.length < 2 ? "disabled" : ""}>${ic("scale")} Comparer (${cmp.sel.length})</button></div></div>`;
  $$(".uni-card").forEach(b => b.onclick = () => {
    const u = b.dataset.u;
    if (cmp.sel.includes(u)) cmp.sel = cmp.sel.filter(x => x !== u);
    else if (cmp.sel.length >= 4) return toast("Maximum 4 établissements");
    else cmp.sel.push(u);
    renderCompare();
  });
  const add = () => { const v = $("#cmpAdd").value.trim(); if (!v) return; if (!cmp.list.includes(v)) cmp.list.push(v); if (cmp.sel.length < 4 && !cmp.sel.includes(v)) cmp.sel.push(v); renderCompare(); };
  $("#cmpAddBtn").onclick = add; $("#cmpAdd").onkeydown = e => e.key === "Enter" && add();
  $("#cmpGo").onclick = () => {
    const items = [...cmp.sel];
    send(`Compare ${items.slice(0, -1).join(", ")} et ${items[items.length - 1]} pour des études d'ingénierie informatique.`,
         { fresh: true, mode: "compare", items, title: items.map(shortName).join(" vs ") });
  };
}

/* =====================================================
   BASE DE CONNAISSANCES
   ===================================================== */
async function renderDocs() {
  const page = $("#docsPage");
  page.innerHTML = `<div class="loading-big"><div class="orb thinking"></div><b>Chargement…</b></div>`;
  try {
    const [d, s] = await Promise.all([api("/documents"), api("/stats")]);
    page.innerHTML = `<div>
      <div class="page-head"><div><h2>La <em>mémoire</em> d'InfoGuide</h2><p>Chaque réponse s'appuie sur ces documents, découpés en extraits et indexés (recherche hybride : sens + mots-clés).</p></div></div>
      <div class="kpis">
        ${kpi("Documents", s.documents, "PDF indexés")}${kpi("Extraits", s.chunks, "chunks vectorisés")}
        ${kpi("Questions", s.questions, "posées au total")}${kpi("Satisfaction", s.likes + s.dislikes ? Math.round(100 * s.likes / (s.likes + s.dislikes)) + "%" : "—", `${s.likes} 👍 · ${s.dislikes} 👎`)}
      </div>
      <div class="doc-grid">${d.documents.map(x => `
        <a class="doc-card" href="${API}/documents/${encodeURIComponent(x.name)}${state.token ? "?t=" + state.token : ""}" target="_blank" rel="noopener">
          <div class="ic">PDF</div><b>${esc(x.name.replace(/\.pdf$/i, ""))}</b>
          <div class="meta"><span>${x.pages ?? "?"} pages</span><span>${x.chunks} extraits</span><span>${x.size_kb} Ko</span></div></a>`).join("")}
        <div class="drop" id="drop">${ic("upload")}<div><b>Ajouter un document</b><br><small>Glisse un PDF ici ou clique — il sera indexé immédiatement.</small></div></div>
      </div></div>`;
    const drop = $("#drop");
    drop.onclick = () => $("#pdfInput").click();
    drop.ondragover = e => { e.preventDefault(); drop.classList.add("over"); };
    drop.ondragleave = () => drop.classList.remove("over");
    drop.ondrop = e => { e.preventDefault(); drop.classList.remove("over"); const f = e.dataTransfer.files[0]; if (f) uploadPdf(f); };
  } catch (e) { page.innerHTML = `<div class="locked"><div class="orb"></div><h3>Serveur injoignable</h3><p>${esc(e.message)}</p></div>`; }
}
const kpi = (label, value, sub, delay = 0) => `<div class="kpi" style="animation-delay:${delay}ms"><small>${label}</small><b>${value}</b><span class="sub">${sub}</span></div>`;

/* =====================================================
   TABLEAU DE BORD ADMIN
   ===================================================== */
async function renderAdmin() {
  const page = $("#adminPage");
  if (!state.user?.is_admin) {
    page.innerHTML = `<div class="locked"><div class="orb"></div><h3>Espace administrateur</h3><p>Connecte-toi avec le compte administrateur (le premier compte créé).</p><button class="btn-primary" id="admLogin">Se connecter</button></div>`;
    $("#admLogin").onclick = () => openAuth("login"); return;
  }
  page.innerHTML = `<div class="loading-big"><div class="orb thinking"></div><b>Calcul des statistiques…</b></div>`;
  let s;
  try { s = await api("/admin/stats"); } catch (e) { page.innerHTML = `<div class="empty">${esc(e.message)}</div>`; return; }
  const sat = s.likes + s.dislikes ? Math.round(100 * s.likes / (s.likes + s.dislikes)) : null;
  page.innerHTML = `<div>
    <div class="page-head"><div><h2>Tableau de <em>bord</em></h2><p>Usage de l'assistant, qualité des réponses et évaluation du pipeline RAG.</p></div>
      <button class="btn-ghost" id="admRefresh">${ic("refresh")} Actualiser</button></div>
    <div class="kpis">
      ${kpi("Questions", s.questions, `${s.questions_24h} ces dernières 24 h`, 0)}
      ${kpi("Utilisateurs", s.users, `${s.conversations} discussions sauvegardées`, 60)}
      ${kpi("Latence moyenne", s.avg_latency + " s", `${s.errors} erreur(s)`, 120)}
      ${kpi("Satisfaction", sat === null ? "—" : sat + "%", `${s.likes} 👍 · ${s.dislikes} 👎`, 180)}
    </div>
    <div class="grid2" style="grid-template-columns:2fr 1fr">
      <div class="card chart"><h4>Questions · 14 derniers jours</h4>${lineChart(s.per_day)}</div>
      <div class="card"><h4>Langues</h4>${donut(s.langs.map(l => ({ label: LANGS[l.lang] || l.lang, n: l.n })))}</div>
    </div>
    <div class="grid3" style="margin-top:16px">
      <div class="card"><h4>Fonctionnalités</h4>${hbars(s.modes.map(m => ({ label: MODES[m.mode] || m.mode, n: m.n })))}</div>
      <div class="card"><h4>Documents les plus cités</h4>${hbars(s.top_sources.map(x => ({ label: x.source, n: x.n })))}</div>
      <div class="card"><h4>Questions fréquentes</h4>${hbars(s.top_questions.map(x => ({ label: x.q, n: x.n })))}</div>
    </div>
    <div class="card" style="margin-top:16px"><h4>📏 Évaluation du RAG <button class="btn-primary" id="runEval" style="text-transform:none;letter-spacing:0">${ic("play")} Lancer l'évaluation</button></h4>
      <div id="evalBox">${evalView(s.eval)}</div></div></div>`;
  $("#admRefresh").onclick = renderAdmin;
  $("#runEval").onclick = async () => {
    const b = $("#runEval"); b.disabled = true; b.innerHTML = "⏳ Évaluation en cours (≈1 min)…";
    try { const r = await api("/admin/eval", { method: "POST" }); $("#evalBox").innerHTML = evalView({ ts: Date.now() / 1000, ...r }); toast("✅ Évaluation terminée"); }
    catch (e) { toast("❌ " + e.message); }
    b.disabled = false; b.innerHTML = `${ic("play")} Relancer`;
  };
}
const LANGS = { auto: "Auto", fr: "Français", en: "English", ar: "العربية", tn: "Derja" };
const MODES = { chat: "💬 Chat", compare: "⚖️ Comparateur", quiz: "🧭 Quiz", vision: "🖼️ Image" };
const PALETTE = ["#3b82f6", "#8b5cf6", "#ff7a3d", "#2dd4bf", "#f43f5e", "#eab308"];

function lineChart(data) {
  const W = 600, H = 190, pl = 28, pb = 22, pt = 10, max = Math.max(1, ...data.map(d => d.n));
  const x = i => pl + i * (W - pl - 10) / (data.length - 1), y = v => pt + (H - pt - pb) * (1 - v / max);
  const pts = data.map((d, i) => `${x(i)},${y(d.n)}`).join(" ");
  const grid = [0, .5, 1].map(f => { const v = Math.round(max * f); return `<line x1="${pl}" x2="${W - 10}" y1="${y(v)}" y2="${y(v)}" stroke="currentColor" opacity=".08"/><text class="axis" x="${pl - 6}" y="${y(v) + 3}" text-anchor="end">${v}</text>`; }).join("");
  return `<svg viewBox="0 0 ${W} ${H}"><defs><linearGradient id="lg" x1="0" x2="1"><stop offset="0" stop-color="#3b82f6"/><stop offset=".5" stop-color="#8b5cf6"/><stop offset="1" stop-color="#ff7a3d"/></linearGradient>
    <linearGradient id="ag" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8b5cf6" stop-opacity=".35"/><stop offset="1" stop-color="#8b5cf6" stop-opacity="0"/></linearGradient></defs>
    ${grid}<polygon points="${x(0)},${H - pb} ${pts} ${x(data.length - 1)},${H - pb}" fill="url(#ag)"/>
    <polyline points="${pts}" fill="none" stroke="url(#lg)" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/>
    ${data.map((d, i) => `<circle cx="${x(i)}" cy="${y(d.n)}" r="${d.n ? 3.5 : 0}" fill="#fff" stroke="#8b5cf6" stroke-width="2"><title>${d.day} : ${d.n}</title></circle>
      ${i % 2 === 0 || i === data.length - 1 ? `<text class="axis" x="${x(i)}" y="${H - 5}" text-anchor="middle">${d.day}</text>` : ""}`).join("")}</svg>`;
}
function donut(items) {
  const total = items.reduce((a, b) => a + b.n, 0);
  if (!total) return `<div class="empty">Pas encore de données</div>`;
  let acc = 0; const R = 52, C = 2 * Math.PI * R;
  const arcs = items.map((it, k) => { const len = C * it.n / total; const s = `<circle r="${R}" cx="70" cy="70" fill="none" stroke="${PALETTE[k % 6]}" stroke-width="18" stroke-dasharray="${len} ${C - len}" stroke-dashoffset="${-acc}" transform="rotate(-90 70 70)"/>`; acc += len; return s; }).join("");
  return `<div style="display:flex;gap:18px;align-items:center;flex-wrap:wrap"><svg viewBox="0 0 140 140" style="width:130px">${arcs}
    <text x="70" y="68" text-anchor="middle" style="font:800 24px var(--display);fill:var(--text)">${total}</text><text x="70" y="86" text-anchor="middle" class="axis">questions</text></svg>
    <div class="legend" style="flex:1">${items.map((it, k) => `<div><i style="background:${PALETTE[k % 6]}"></i>${esc(it.label)}<span>${Math.round(100 * it.n / total)}%</span></div>`).join("")}</div></div>`;
}
function hbars(items) {
  if (!items.length) return `<div class="empty">Pas encore de données</div>`;
  const max = Math.max(...items.map(i => i.n));
  return items.map(i => `<div class="hbar"><span class="l" title="${esc(i.label)}">${esc(i.label)}</span><span class="b"><div style="width:${100 * i.n / max}%"></div></span><span class="v">${i.n}</span></div>`).join("");
}
function evalView(e) {
  if (!e) return `<div class="empty">Aucune évaluation pour l'instant. Lance-la pour mesurer la qualité du RAG sur le jeu de test (<code>eval/testset.json</code>).</div>`;
  const s = e.summary, pct = v => v == null ? "—" : Math.round(v * 100) + "%";
  return `<p class="muted tiny" style="margin-bottom:12px">Dernière exécution : ${new Date(e.ts * 1000).toLocaleString("fr-FR")} · ${s.n} questions · top-${s.k}</p>
    <div class="kpis">${kpi("Hit@k", pct(s.hit_rate), "bonne source retrouvée")}${kpi("MRR", s.mrr, "rang moyen inverse")}
      ${kpi("Mots-clés", pct(s.keyword_recall), "couverture dans la réponse")}${kpi("Note du juge", s.judge_avg ? s.judge_avg + "/5" : "—", `latence ${s.latency_avg}s`)}</div>
    <div style="overflow-x:auto"><table class="tbl"><thead><tr><th>Question</th><th>Source</th><th>Mots-clés</th><th>Juge</th></tr></thead><tbody>
    ${e.rows.map(r => `<tr><td>${esc(r.question)}</td><td><span class="badge ${r.hit ? "ok" : "ko"}">${r.hit ? "✓" : "✗"} ${esc(r.expected)}</span></td><td>${pct(r.keyword_recall)}</td><td>${r.judge ?? "—"}/5</td></tr>`).join("")}
    </tbody></table></div>`;
}

/* =====================================================
   AUTHENTIFICATION
   ===================================================== */
let authMode = "login";
function openAuth(mode = "login") { setAuthMode(mode); $("#authErr").textContent = ""; $("#authModal").classList.add("show"); setTimeout(() => $("#authForm [name=email]").focus(), 50); }
function setAuthMode(m) {
  authMode = m;
  $$(".tabs button").forEach(b => b.classList.toggle("on", b.dataset.tab === m));
  $(".reg-only").hidden = m !== "register";
  $("#authForm [name=name]").required = m === "register";
  $("#authTitle").textContent = m === "login" ? "Bon retour 👋" : "Rejoins InfoGuide ✨";
  $("#authSub").textContent = m === "login" ? "Connecte-toi pour retrouver ton historique sur tous tes appareils." : "Crée ton compte : ton historique sera sauvegardé et synchronisé.";
  $("#authSubmit").textContent = m === "login" ? "Se connecter" : "Créer mon compte";
  $("#authForm [name=password]").autocomplete = m === "login" ? "current-password" : "new-password";
}
$$(".tabs button").forEach(b => b.onclick = () => setAuthMode(b.dataset.tab));
$("#authForm").onsubmit = async e => {
  e.preventDefault();
  const f = Object.fromEntries(new FormData(e.target));
  $("#authErr").textContent = ""; $("#authSubmit").disabled = true;
  try {
    const j = await api(authMode === "login" ? "/auth/login" : "/auth/register", { method: "POST", json: f });
    await onLogin(j.token, j.user);
    $("#authModal").classList.remove("show"); e.target.reset();
    toast(`Salut ${j.user.name} ! ${j.user.is_admin ? "👑 Tu es administrateur." : ""}`);
  } catch (err) { $("#authErr").textContent = err.message; }
  $("#authSubmit").disabled = false;
};
async function onLogin(token, user) {
  state.token = token; state.user = user; LS.set("ig.token", token);
  // on transfère les discussions du mode invité vers le compte
  const guest = LS.get("ig.convs", []).filter(c => c.msgs.length);
  for (const c of guest) await api(`/conversations/${c.id}`, { method: "PUT", json: c }).catch(() => {});
  if (guest.length) { LS.del("ig.convs"); toast(`☁️ ${guest.length} discussion(s) importée(s) dans ton compte`); }
  await loadConversations();
  renderHistFoot(); renderHistory(); renderChat();
  if (state.view === "admin") renderAdmin();
}
async function logout(silent) {
  if (!silent) api("/auth/logout", { method: "POST" }).catch(() => {});
  state.token = null; state.user = null; LS.del("ig.token");
  await loadConversations();
  renderHistFoot(); renderHistory(); renderChat();
  if (state.view === "admin") setView("chat");
  if (!silent) toast("👋 À bientôt !"); else toast("Session expirée, reconnecte-toi");
}
$("#userBtn").onclick = () => state.user ? (openHist(), toast(`Connecté(e) : ${state.user.email}`)) : openAuth("login");

/* Petite modale de saisie */
function promptModal(title, value) {
  return new Promise(resolve => {
    const m = $("#promptModal"); $("#pmTitle").textContent = title; $("#pmInput").value = value || "";
    m.classList.add("show"); setTimeout(() => $("#pmInput").select(), 30);
    const done = v => { m.classList.remove("show"); $("#pmOk").onclick = null; $("#pmInput").onkeydown = null; resolve(v); };
    $("#pmOk").onclick = () => done($("#pmInput").value.trim());
    $("#pmInput").onkeydown = e => { if (e.key === "Enter") done($("#pmInput").value.trim()); if (e.key === "Escape") done(null); };
    $$("[data-close]", m).forEach(b => b.onclick = () => done(null));
  });
}
$$(".overlay").forEach(o => o.addEventListener("click", e => { if (e.target === o || e.target.closest("[data-close]") && o.id === "authModal") o.classList.remove("show"); }));

/* =====================================================
   DIVERS : thème, langue, sidebar mobile, statut, raccourcis
   ===================================================== */
function applyTheme() {
  document.documentElement.dataset.theme = state.theme;
  $("#themeBtn").innerHTML = ic(state.theme === "dark" ? "sun" : "moon");
}
$("#themeBtn").onclick = () => { state.theme = state.theme === "dark" ? "light" : "dark"; LS.set("ig.theme", state.theme); applyTheme(); };

function applyLang() { $$("#langPills button").forEach(b => b.classList.toggle("on", b.dataset.l === state.lang)); }
$$("#langPills button").forEach(b => b.onclick = () => {
  state.lang = b.dataset.l; LS.set("ig.lang", state.lang); applyLang();
  toast(state.lang === "tn" ? "Behi ! Taw nehki m3ak bel derja 🇹🇳" : `🌐 Langue des réponses : ${b.textContent}`);
});

function openHist() { $("#history").classList.add("open"); $("#scrim").classList.add("show"); }
function closeHist() { $("#history").classList.remove("open"); $("#scrim").classList.remove("show"); }
$("#openHist").onclick = openHist; $("#closeHist").onclick = closeHist; $("#scrim").onclick = closeHist;
$("#searchConv").oninput = renderHistory;
$("#newChat").onclick = () => { if (state.streaming || state.shared) return; newConv(); setView("chat"); renderChat(); renderHistory(); closeHist(); input.focus(); };
$$(".rail-btn[data-view]").forEach(b => b.onclick = () => { if (state.shared && b.dataset.view !== "chat") return location.href = "/"; setView(b.dataset.view); if (b.dataset.view === "chat") renderChat(); });

async function health() {
  const st = $("#status");
  try { const j = await api("/health"); st.className = "status on"; $(".st-txt", st).textContent = j.model.replace(/-instant|-versatile/, ""); st.title = `En ligne · ${j.chunks} extraits indexés`; }
  catch { st.className = "status off"; $(".st-txt", st).textContent = "Hors ligne"; }
}
document.addEventListener("keydown", e => {
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") { e.preventDefault(); $("#newChat").click(); }
  if (e.key === "Escape") { $$(".overlay.show").forEach(o => o.classList.remove("show")); closeHist(); }
});

/* =====================================================
   INIT
   ===================================================== */
(async function init() {
  hydrateIcons(); applyTheme(); applyLang(); updateSend();
  setView("chat");
  const m = location.pathname.match(/^\/s\/([\w-]+)/);
  if (m) {                                   // page de partage en lecture seule
    try {
      const sh = await api(`/api/share/${m[1]}`);
      state.shared = { title: sh.title, msgs: sh.msgs };
      $("#sharedBanner").hidden = false; $("#composerWrap").hidden = true; $("#shareBtn").hidden = true;
      $("#viewTitle").textContent = sh.title;
    } catch { toast("Lien de partage introuvable"); }
  }
  if (state.token) {
    try { state.user = await api("/auth/me"); } catch { state.token = null; LS.del("ig.token"); }
  }
  await loadConversations();
  renderHistFoot(); renderHistory(); renderChat();
  if (state.shared) $("#viewTitle").textContent = state.shared.title;
  health(); setInterval(health, 20000);
  if (!state.shared) input.focus();
})();
