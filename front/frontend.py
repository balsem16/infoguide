# =====================================================
# 🧭 InfoGuide — Interface Streamlit
# Lancer (2 terminaux, depuis le dossier du projet) :
#   1) uvicorn back.backend:app --reload
#   2) streamlit run front/frontend.py
# =====================================================
import base64
import io
import json
import os
import re
import time
import uuid
from datetime import datetime
from pathlib import Path

import pandas as pd
import requests
import streamlit as st

API = os.getenv("INFOGUIDE_API", "http://127.0.0.1:8000")          # appelé par le serveur Streamlit
PUBLIC_API = os.getenv("INFOGUIDE_PUBLIC_API", API)                  # liens ouverts par le navigateur (PDF…)
LOCAL_MODE = os.getenv("INFOGUIDE_LOCAL", "1") == "1"                 # 0 = démo publique multi-utilisateurs
HERE = Path(__file__).resolve().parent
ASSETS = HERE / "assets"
DATA_DIR = Path(os.getenv("INFOGUIDE_DATA_DIR", HERE.parent / "data"))
GUEST_FILE = DATA_DIR / "historique_invite.json"
AUTHOR = "Balsam Khlil"
GITHUB_URL = "https://github.com/balsem16"
REPO_URL = "https://github.com/balsem16/infoguide"
LINKEDIN_URL = "https://www.linkedin.com/in/balsam-khlil-635301439/"
VERSION = "3.1"
SESSION_FILE = DATA_DIR / "session_streamlit.json"   # « rester connecté » après un F5 (mode local uniquement)

st.set_page_config(page_title="InfoGuide · Ta boussole en informatique", page_icon="🧭",
                   layout="wide", initial_sidebar_state="expanded",
                   menu_items={"Get help": REPO_URL, "Report a bug": REPO_URL + "/issues",
                               "About": f"**InfoGuide {VERSION}** · assistant IA d'orientation (RAG) · par {AUTHOR}"})

# =====================================================
# 🎨 STYLE
# =====================================================
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,600;12..96,800&family=Manrope:wght@400;500;600;700&display=swap');
:root{--grad:linear-gradient(120deg,#3b82f6 0%,#8b5cf6 50%,#ff7a3d 100%);--line:rgba(148,163,255,.14);--muted:#8a90b4}
html,body,[class*="css"],.stMarkdown,.stButton button,input,textarea{font-family:'Manrope',system-ui,sans-serif!important}
.stApp{background:
  radial-gradient(900px 500px at 85% -10%,rgba(59,130,246,.16),transparent 60%),
  radial-gradient(700px 500px at 10% 110%,rgba(255,122,61,.09),transparent 60%),#080b18}
[data-testid="stHeader"]{background:rgba(8,11,24,.75);backdrop-filter:blur(12px);border-bottom:1px solid var(--line)}
.stAppDeployButton,[data-testid="stMainMenu"] ~ div:has(.stAppDeployButton),footer{display:none!important}
.block-container{padding-top:4.2rem;max-width:1080px}

/* ---------- Sidebar / historique ---------- */
[data-testid="stSidebar"]{background:#0c1024;border-right:1px solid var(--line)}
[data-testid="stSidebar"] .block-container{padding-top:1rem}
.brand{display:flex;align-items:center;gap:12px;margin:2px 0 14px}
.brand .orb{width:40px;height:40px;border-radius:50%;background:conic-gradient(from 0deg,#3b82f6,#8b5cf6,#ff7a3d,#2dd4bf,#3b82f6);box-shadow:0 0 22px rgba(99,102,241,.5);position:relative;animation:spin 8s linear infinite}
.brand .orb::after{content:"";position:absolute;inset:22%;border-radius:50%;background:radial-gradient(circle at 35% 30%,rgba(255,255,255,.9),transparent 70%)}
@keyframes spin{to{transform:rotate(360deg)}}
.brand b{font-family:'Bricolage Grotesque',system-ui,sans-serif;font-size:22px;letter-spacing:-.5px;display:block;line-height:1}
.brand small{color:var(--muted);font-size:12px}
.hgroup{font-size:10.5px;font-weight:700;letter-spacing:1.2px;text-transform:uppercase;color:#5c6288;margin:16px 0 4px 4px}
[data-testid="stSidebar"] [class*="st-key-conv_"] button{justify-content:flex-start;text-align:left;border:1px solid transparent;background:transparent;padding:6px 10px;min-height:38px}
[data-testid="stSidebar"] [class*="st-key-conv_"] button:hover{background:rgba(148,163,255,.08);border-color:transparent}
[data-testid="stSidebar"] [class*="st-key-conv_"] button p{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-size:13.5px}
[data-testid="stSidebar"] .st-key-active_conv [class*="st-key-conv_"] button{background:linear-gradient(120deg,rgba(59,130,246,.2),rgba(255,122,61,.12))!important;border-left:3px solid #8b5cf6!important;border-radius:10px}
[data-testid="stSidebar"] [data-testid="stPopover"] button{border:0;background:transparent;padding:4px;min-height:38px}
.st-key-new_chat button{background:#eef0fb!important;color:#080b18!important;border:0!important;font-weight:700;border-radius:14px;min-height:46px}
.st-key-new_chat button:hover{transform:translateY(-1px);box-shadow:0 10px 24px -10px rgba(59,130,246,.7)}
.guest{padding:14px;border-radius:14px;border:1px solid var(--line);background:linear-gradient(120deg,rgba(59,130,246,.14),rgba(255,122,61,.10));font-size:12.5px;line-height:1.5;margin-bottom:8px}
.guest b{font-size:13.5px;display:block;margin-bottom:2px}
.usercard{display:flex;gap:10px;align-items:center;padding:6px 2px 10px}
.usercard .av{width:38px;height:38px;border-radius:11px;background:var(--grad);display:grid;place-items:center;font-weight:800;color:#fff}
.usercard small{color:var(--muted);font-size:11.5px;display:block}

/* ---------- Boutons ---------- */
.stButton button,.stDownloadButton button,[data-testid="stPopover"] button{border-radius:12px;font-weight:600;transition:all .2s}
.stButton button[kind="primary"]{background:var(--grad);border:0;box-shadow:0 10px 24px -12px rgba(99,102,241,.9)}
.stButton button[kind="primary"]:hover{filter:brightness(1.08);transform:translateY(-1px)}

/* ---------- Accueil ---------- */
.eyebrow{display:inline-flex;gap:8px;align-items:center;font-size:12px;font-weight:700;color:var(--muted);padding:5px 12px 5px 5px;border-radius:30px;border:1px solid var(--line);background:rgba(17,21,44,.7)}
.eyebrow b{background:var(--grad);color:#fff;padding:3px 9px;border-radius:20px;font-size:10.5px}
.hero h1{font-family:'Bricolage Grotesque',system-ui,sans-serif!important;font-weight:800!important;font-size:clamp(38px,5vw,58px)!important;line-height:1!important;letter-spacing:-2px;margin:18px 0 14px!important;padding:0!important}
.grad{background:var(--grad);-webkit-background-clip:text;background-clip:text;color:transparent}
.hero p{color:var(--muted);font-size:16px;line-height:1.65;max-width:470px}
.photo img{border-radius:26px!important;box-shadow:0 30px 60px -25px rgba(0,0,0,.8);border:1px solid var(--line)}
.label{font-size:11.5px;font-weight:700;letter-spacing:1.3px;text-transform:uppercase;color:#5c6288;margin:26px 0 10px}
[class*="st-key-starter_"] button,[class*="st-key-feat_"] button{min-height:96px;border-radius:18px;border:1px solid var(--line);background:#0f1329;text-align:left;justify-content:flex-start;align-items:flex-start;padding:16px;white-space:normal}
[class*="st-key-starter_"] button:hover,[class*="st-key-feat_"] button:hover{border-color:rgba(139,92,246,.6);transform:translateY(-3px);box-shadow:0 16px 30px -18px rgba(0,0,0,.8)}
[class*="st-key-feat_"] button{background:linear-gradient(120deg,rgba(59,130,246,.18),rgba(139,92,246,.12),rgba(255,122,61,.14))}
[class*="st-key-starter_"] button p,[class*="st-key-feat_"] button p{font-size:14.5px;font-weight:700;line-height:1.4}

/* ---------- Chat ---------- */
[data-testid="stChatMessage"]{background:transparent;padding:6px 0;gap:14px}
[data-testid="stChatMessage"]:has([aria-label="Chat message from user"]),
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]){flex-direction:row-reverse;text-align:right}
[data-testid="stChatMessageAvatarUser"] + div [data-testid="stMarkdownContainer"],
.st-key-umsg [data-testid="stMarkdownContainer"]{display:inline-block}
.ububble{display:inline-block;text-align:left;background:#2a50d8;color:#fff;padding:11px 16px;border-radius:20px 20px 6px 20px;font-size:15px;line-height:1.6;box-shadow:0 10px 24px -14px rgba(47,91,224,.9);max-width:100%;white-space:pre-wrap;word-break:break-word}
.botname{font-size:12.5px;font-weight:800;display:flex;gap:8px;align-items:center;margin-bottom:2px}
.botname span{font-size:10.5px;padding:2px 7px;border-radius:6px;background:#161b37;color:var(--muted)}
[data-testid="stChatMessage"] [data-testid="stMarkdownContainer"] strong{background:linear-gradient(transparent 62%,rgba(59,130,246,.3) 0)}
[data-testid="stChatMessage"] blockquote{border-left:3px solid #ff7a3d;background:rgba(255,122,61,.07);border-radius:0 10px 10px 0;padding:6px 14px}
.srcs{display:flex;flex-wrap:wrap;gap:6px;margin:6px 0 2px}
.src{display:inline-flex;gap:6px;align-items:center;font-size:12px;font-weight:600;padding:4px 10px 4px 4px;border-radius:20px;border:1px solid var(--line);background:#0f1329;color:var(--muted)!important;text-decoration:none!important}
.src:hover{border-color:#3b82f6;color:#eef0fb!important}
.src b{width:19px;height:19px;border-radius:50%;display:grid;place-items:center;background:var(--grad);color:#fff;font-size:10.5px}
.meta{font-size:11.5px;color:#5c6288}
.fulabel{font-size:10.5px;font-weight:700;letter-spacing:1px;text-transform:uppercase;color:#5c6288;margin-top:6px}
[class*="st-key-fu_"] button{border:1px dashed rgba(148,163,255,.25);background:transparent;font-size:13.5px;justify-content:flex-start}
[class*="st-key-fu_"] button:hover{border-style:solid;border-color:#3b82f6;background:rgba(59,130,246,.06)}
[data-testid="stChatInput"]{border-radius:20px!important}
[data-testid="stBottomBlockContainer"]{background:linear-gradient(transparent,#080b18 35%)}

/* ---------- Pages ---------- */
.ptitle{font-family:'Bricolage Grotesque',system-ui,sans-serif;font-weight:800;font-size:clamp(30px,3.6vw,42px);letter-spacing:-1.2px;line-height:1.05;margin:0 0 6px}
.psub{color:var(--muted);font-size:15px;margin-bottom:20px;max-width:620px}
.card{padding:20px;border-radius:18px;border:1px solid var(--line);background:#0f1329;height:100%}
.card h4{font-size:12px!important;font-weight:700;letter-spacing:1px;text-transform:uppercase;color:var(--muted);margin:0 0 12px!important;padding:0!important}
.rhero{text-align:center;padding:34px 20px;border-radius:26px;border:1px solid var(--line);background:linear-gradient(120deg,rgba(59,130,246,.16),rgba(139,92,246,.12),rgba(255,122,61,.14));margin-bottom:16px}
.rhero small{font-size:12px;font-weight:700;letter-spacing:1.4px;text-transform:uppercase;color:var(--muted)}
.rhero h2{font-family:'Bricolage Grotesque',system-ui,sans-serif;font-weight:800;font-size:clamp(30px,4vw,46px);letter-spacing:-1.4px;margin:6px 0 8px}
.rhero p{color:#c4c8e4;max-width:580px;margin:auto}
.bigorb{width:72px;height:72px;margin:0 auto 14px;border-radius:50%;background:conic-gradient(from 0deg,#3b82f6,#8b5cf6,#ff7a3d,#2dd4bf,#3b82f6);box-shadow:0 0 40px rgba(139,92,246,.55);animation:spin 6s linear infinite}
.pills{display:flex;flex-wrap:wrap;gap:7px}.pill{padding:6px 12px;border-radius:20px;background:#161b37;font-size:13px;font-weight:600}
.check{display:flex;gap:10px;margin-bottom:10px;font-size:14px;line-height:1.5}
.check i{width:22px;height:22px;border-radius:7px;background:rgba(45,212,191,.15);color:#2dd4bf;display:grid;place-items:center;font-style:normal;font-weight:800;font-size:12px;flex-shrink:0}
.uni{display:flex;gap:12px;padding:9px 0;border-bottom:1px solid var(--line)}.uni:last-child{border:0}
.uni .n{width:30px;height:30px;border-radius:9px;background:linear-gradient(120deg,rgba(59,130,246,.3),rgba(255,122,61,.25));display:grid;place-items:center;font-weight:800;font-size:13px;flex-shrink:0}
.uni small{display:block;color:var(--muted);font-size:12.5px}
.qstep{color:#60a5fa;font-weight:700;font-size:13px}
.qtitle{font-family:'Bricolage Grotesque',system-ui,sans-serif;font-weight:800;font-size:clamp(24px,3vw,34px);letter-spacing:-.8px;margin:4px 0 18px}
[class*="st-key-qopt_"] button{min-height:64px;border-radius:16px;border:1.5px solid var(--line);background:#0f1329;justify-content:flex-start;font-size:15px}
[class*="st-key-qopt_"] button:hover{border-color:#3b82f6;background:rgba(59,130,246,.08);transform:translateY(-2px)}
.doc{display:block;padding:18px;border-radius:18px;border:1px solid var(--line);background:#0f1329;text-decoration:none!important;color:#eef0fb!important;transition:all .2s;margin-bottom:12px}
.doc:hover{transform:translateY(-3px);border-color:rgba(139,92,246,.6)}
.doc span.ic{display:grid;width:42px;height:50px;border-radius:7px 13px 7px 7px;background:linear-gradient(160deg,#f43f5e,#ff7a3d);display:grid;place-items:end center;padding-bottom:7px;font-weight:800;font-size:10.5px;color:#fff;margin-bottom:12px}
.doc b{font-size:15px;display:block;margin-bottom:8px}
.doc span.ic{margin-bottom:12px;color:#fff;font-weight:800;font-size:10.5px;padding:0 0 7px;border-radius:7px 13px 7px 7px}
.doc span:not(.ic){display:inline-block;white-space:nowrap;margin-bottom:5px;font-size:11.5px;font-weight:600;padding:3px 8px;border-radius:7px;background:#161b37;color:var(--muted);margin-right:5px}
[data-testid="stHeaderActionElements"]{display:none!important}
[data-testid="stVerticalBlockBorderWrapper"] h4{font-size:16px!important;padding-top:0!important}
[data-testid="stMetric"]{padding:16px 18px;border-radius:18px;border:1px solid var(--line);background:#0f1329}
[data-testid="stMetricValue"]{font-family:'Bricolage Grotesque',system-ui,sans-serif;font-weight:800}
.offline{padding:14px 18px;border-radius:14px;border:1px solid rgba(244,63,94,.4);background:rgba(244,63,94,.08);margin-bottom:16px}

/* ---------- v3.1 : touches pro ---------- */
.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin:20px 0 2px}
.stat{display:flex;align-items:center;gap:8px;padding:9px 10px;border-radius:13px;border:1px solid var(--line);background:rgba(15,19,41,.8);min-width:0}
.stat b{font-family:'Bricolage Grotesque',system-ui,sans-serif;font-size:19px;line-height:1}
.stat small{display:block;color:var(--muted);font-size:10.5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.stat i{font-style:normal;font-size:17px}
.status-pill{display:inline-flex;align-items:center;gap:8px;font-size:12px;padding:7px 11px;border-radius:12px;border:1px solid var(--line);background:#0f1329;color:var(--muted);width:100%}
.status-pill code{background:transparent!important;color:#c4c8e4!important;font-size:11.5px;padding:0}
.dot{width:8px;height:8px;border-radius:50%;background:#22c55e;box-shadow:0 0 0 4px rgba(34,197,94,.15);flex-shrink:0}
.dot.off{background:#f43f5e;box-shadow:0 0 0 4px rgba(244,63,94,.15)}
[class*="st-key-act_"] button,[class*="st-key-regen_"] button{border:0;background:transparent;color:var(--muted);min-height:32px;padding:2px 8px}
[class*="st-key-act_"] button:hover,[class*="st-key-regen_"] button:hover{background:rgba(148,163,255,.08);color:#eef0fb}
[data-testid="stExpander"] details{border-radius:14px;border:1px solid var(--line);background:rgba(15,19,41,.6)}
[data-testid="stExpander"] summary{font-size:13px;color:var(--muted)}
.xsrc{padding:10px 0;border-bottom:1px solid var(--line)}.xsrc:last-child{border:0}
.xsrc a{font-weight:700;font-size:13px;color:#93b4ff!important;text-decoration:none}
.xsrc p{color:#a3a9cc;font-size:13px;line-height:1.55;margin:4px 0 0!important}
[class*="st-key-fu_"] label p{font-size:10.5px!important;font-weight:700;letter-spacing:1px;text-transform:uppercase;color:#5c6288!important}
[class*="st-key-fu_"] button{border:1px dashed rgba(148,163,255,.28)!important;background:transparent!important}
[class*="st-key-fu_"] button:hover{border-style:solid!important;border-color:#3b82f6!important;background:rgba(59,130,246,.08)!important}
/* Cartes établissements */
[class*="st-key-uc_"]{border:1.5px solid var(--line);border-radius:18px;background:#0f1329;padding:16px;transition:all .2s}
[class*="st-key-uc_"]:hover{border-color:rgba(148,163,255,.35);transform:translateY(-2px)}
[class*="st-key-uc_"]:has(input[type="checkbox"]:checked){border-color:#ff7a3d;box-shadow:0 0 0 3px rgba(255,122,61,.15);background:linear-gradient(160deg,rgba(255,122,61,.08),#0f1329 60%)}
.uc-top{display:flex;gap:12px;align-items:center;margin-bottom:10px}
.mono{width:44px;height:44px;border-radius:13px;display:grid;place-items:center;font-family:'Bricolage Grotesque',system-ui,sans-serif;font-weight:800;font-size:15px;color:#fff;flex-shrink:0}
.uc-top b{font-size:15px;line-height:1.25;display:block}
.badge{display:inline-block;font-size:10.5px;font-weight:800;letter-spacing:.6px;text-transform:uppercase;padding:3px 8px;border-radius:7px;margin-top:3px}
.badge.pub{background:rgba(45,212,191,.14);color:#2dd4bf}.badge.pri{background:rgba(255,122,61,.14);color:#ff9a66}.badge.na{background:#161b37;color:var(--muted)}
.uc-addr{font-size:12.5px;color:var(--muted);margin-bottom:10px;min-height:18px}
.chips{display:flex;flex-wrap:wrap;gap:5px;min-height:56px;align-content:flex-start}
.chips span{font-size:11.5px;font-weight:600;padding:4px 9px;border-radius:20px;background:#161b37;color:#c4c8e4}
/* À propos */
.step{padding:18px;border-radius:18px;border:1px solid var(--line);background:#0f1329;height:100%}
.step .n{width:34px;height:34px;border-radius:11px;background:var(--grad);display:grid;place-items:center;font-weight:800;color:#fff;margin-bottom:12px}
.step b{display:block;font-size:15px;margin-bottom:4px}.step p{font-size:13.5px;color:var(--muted);line-height:1.55;margin:0}
.stack{display:flex;flex-wrap:wrap;gap:8px}
.stack span{font-size:13px;font-weight:700;padding:8px 13px;border-radius:12px;border:1px solid var(--line);background:#0f1329}
.author{display:flex;gap:16px;align-items:center;padding:22px;border-radius:20px;border:1px solid var(--line);background:linear-gradient(120deg,rgba(59,130,246,.14),rgba(139,92,246,.10),rgba(255,122,61,.12))}
.author .av{width:62px;height:62px;border-radius:18px;background:var(--grad);display:grid;place-items:center;font-family:'Bricolage Grotesque',system-ui,sans-serif;font-weight:800;font-size:26px;color:#fff;flex-shrink:0}
.author b{font-size:18px;display:block}.author small{color:#c4c8e4;font-size:13.5px}
.author a{display:inline-block;margin:8px 8px 0 0;font-size:13px;font-weight:700;padding:6px 12px;border-radius:10px;background:rgba(8,11,24,.6);border:1px solid var(--line);color:#eef0fb!important;text-decoration:none}
.foot{margin-top:48px;padding-top:18px;border-top:1px solid var(--line);display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px;font-size:12.5px;color:#5c6288}
.foot a{color:#8a90b4!important;text-decoration:none}
.offcard{max-width:640px;margin:40px auto;text-align:center;padding:34px;border-radius:24px;border:1px solid rgba(244,63,94,.35);background:rgba(244,63,94,.06)}
.offcard h3{font-family:'Bricolage Grotesque',system-ui,sans-serif;font-size:26px;margin:10px 0 8px!important}
.offcard p{color:#c4c8e4}
.offcard code{font-size:13px}
@media (max-width:640px){
  .stats{grid-template-columns:repeat(2,1fr)}
  .hero h1{font-size:34px!important}.block-container{padding-left:1rem;padding-right:1rem}
  .ptitle{font-size:28px}.stats{gap:6px}.stat{padding:8px 10px}
}
</style>
""", unsafe_allow_html=True)

# =====================================================
# 🔌 API
# =====================================================
class ApiError(Exception):
    pass


def api(method, path, **kw):
    headers = kw.pop("headers", {})
    try:                                   # IP réelle du visiteur (derrière nginx / Hugging Face)
        xff = st.context.headers.get("X-Forwarded-For")
        ip = xff.split(",")[0].strip() if xff else st.context.ip_address
        if ip:
            headers["X-Forwarded-For"] = ip
    except Exception:
        pass
    if st.session_state.get("token"):
        headers["Authorization"] = "Bearer " + st.session_state.token
    try:
        r = requests.request(method, API + path, headers=headers, timeout=kw.pop("timeout", 60), **kw)
    except requests.exceptions.ConnectionError:
        raise ApiError("Backend injoignable : lance `uvicorn back.backend:app --reload`") from None
    if r.status_code >= 400:
        try:
            msg = r.json().get("detail", r.text)
        except Exception:
            msg = r.text
        if r.status_code == 401 and st.session_state.get("token") and path not in ("/auth/login",):
            st.session_state.token, st.session_state.user = None, None
        raise ApiError(str(msg))
    return r if kw.get("stream") else r.json()


@st.cache_data(ttl=15, show_spinner=False)
def health():
    try:
        return requests.get(API + "/health", timeout=3).json()
    except Exception:
        return None


@st.cache_data(ttl=30, show_spinner=False)
def public_stats():
    try:
        return requests.get(API + "/stats", timeout=5).json()
    except Exception:
        return None


@st.cache_data(ttl=300, show_spinner=False)
def university_details():
    try:
        return requests.get(API + "/universities/details", timeout=10).json()["universities"]
    except Exception:
        return []


@st.cache_data(ttl=300, show_spinner=False)
def universities():
    try:
        return requests.get(API + "/universities", timeout=10).json()["universities"]
    except Exception:
        return []


# =====================================================
# 🧠 ÉTAT & HISTORIQUE
# =====================================================
ss = st.session_state
for k, v in {"token": None, "user": None, "convs": None, "current": None, "lang": "auto", "k": 6, "sent_files": set(), "followups": True,
             "pending": None, "quiz_step": 0, "quiz_answers": {}, "quiz_result": None, "cmp_sel": []}.items():
    ss.setdefault(k, v)


def now_ms():
    return int(time.time() * 1000)


def load_convs():
    if ss.user:
        try:
            ss.convs = api("GET", "/conversations")["conversations"]
        except ApiError:
            ss.convs = []
    elif LOCAL_MODE:
        try:
            ss.convs = json.loads(GUEST_FILE.read_text(encoding="utf-8"))
        except Exception:
            ss.convs = []
    else:                                  # démo publique : l'historique invité vit dans la session
        ss.convs = []


def persist(c):
    if ss.user:
        try:
            api("PUT", f"/conversations/{c['id']}", json=c)
        except ApiError:
            st.toast("⚠️ Sauvegarde cloud impossible")
    elif LOCAL_MODE:
        GUEST_FILE.parent.mkdir(parents=True, exist_ok=True)
        GUEST_FILE.write_text(json.dumps([x for x in ss.convs if x["msgs"]], ensure_ascii=False), encoding="utf-8")


def cur():
    return next((c for c in ss.convs if c["id"] == ss.current), None)


def new_conv(title="Nouvelle discussion", mode=None):
    empty = next((c for c in ss.convs if not c["msgs"]), None)
    c = empty or {"id": uuid.uuid4().hex[:12], "title": title, "msgs": [], "pinned": False, "updated": now_ms()}
    c["title"], c["mode"] = title, mode
    if not empty:
        ss.convs.insert(0, c)
    ss.current = c["id"]
    return c


def delete_conv(cid):
    ss.convs = [c for c in ss.convs if c["id"] != cid]
    if ss.user:
        try:
            api("DELETE", f"/conversations/{cid}")
        except ApiError:
            pass
    else:
        persist({"id": cid})
    if ss.current == cid:
        ss.current = None


def group_of(c):
    if c.get("pinned"):
        return "📌 Épinglées"
    d = datetime.fromtimestamp(c["updated"] / 1000).date()
    delta = (datetime.now().date() - d).days
    return "Aujourd'hui" if delta == 0 else "Hier" if delta == 1 else "7 derniers jours" if delta < 7 \
        else "30 derniers jours" if delta < 30 else "Plus ancien"


def conv_icon(c):
    return {"compare": "⚖️", "quiz": "🧭"}.get(c.get("mode"), "🖼️" if any(m.get("image") for m in c["msgs"]) else "💬")


def save_session():
    if not LOCAL_MODE:                     # jamais de session partagée sur une démo publique
        return
    SESSION_FILE.parent.mkdir(parents=True, exist_ok=True)
    if ss.token:
        SESSION_FILE.write_text(json.dumps({"token": ss.token}), encoding="utf-8")
    else:
        SESSION_FILE.unlink(missing_ok=True)


if ss.convs is None:                       # 1er chargement de la page : on restaure la session
    try:
        if not LOCAL_MODE:
            raise FileNotFoundError
        ss.token = json.loads(SESSION_FILE.read_text(encoding="utf-8"))["token"]
        ss.user = api("GET", "/auth/me")
    except Exception:
        ss.token, ss.user = None, None
    load_convs()


# =====================================================
# 🔐 COMPTE
# =====================================================
def after_login(j):
    ss.token, ss.user = j["token"], j["user"]
    save_session()
    guest = [c for c in (ss.convs or []) if c["msgs"]]
    for c in guest:                                     # import de l'historique invité
        try:
            api("PUT", f"/conversations/{c['id']}", json=c)
        except ApiError:
            pass
    if guest and LOCAL_MODE:
        GUEST_FILE.unlink(missing_ok=True)
    load_convs()
    ss.current = None


@st.dialog("Mon compte InfoGuide")
def account_dialog():
    st.markdown('<div class="bigorb" style="width:54px;height:54px"></div>', unsafe_allow_html=True)
    t1, t2 = st.tabs(["Connexion", "Inscription"])
    with t1:
        with st.form("login"):
            email = st.text_input("Email", placeholder="toi@exemple.tn")
            pw = st.text_input("Mot de passe", type="password")
            if st.form_submit_button("Se connecter", type="primary", width="stretch"):
                try:
                    after_login(api("POST", "/auth/login", json={"email": email, "password": pw}))
                    st.rerun()
                except ApiError as e:
                    st.error(str(e))
    with t2:
        with st.form("register"):
            name = st.text_input("Prénom", placeholder="Senda")
            email = st.text_input("Email ", placeholder="toi@exemple.tn")
            pw = st.text_input("Mot de passe (6 caractères min.)", type="password")
            if st.form_submit_button("Créer mon compte", type="primary", width="stretch"):
                try:
                    after_login(api("POST", "/auth/register", json={"email": email, "name": name, "password": pw}))
                    st.rerun()
                except ApiError as e:
                    st.error(str(e))
    st.caption("💡 Le premier compte créé devient administrateur (accès au tableau de bord).")


@st.dialog("Renommer la discussion")
def rename_dialog(cid):
    c = next(x for x in ss.convs if x["id"] == cid)
    t = st.text_input("Nouveau titre", value=c["title"], max_chars=80)
    if st.button("Valider", type="primary"):
        c["title"] = t.strip() or c["title"]
        persist(c)
        st.rerun()


# =====================================================
# 💬 OUTILS CHAT
# =====================================================
LANGS = {"auto": "Auto", "fr": "FR", "en": "EN", "ar": "ع", "tn": "Derja"}


def image_to_data_url(file, max_side):
    from PIL import Image
    img = Image.open(file).convert("RGB")
    img.thumbnail((max_side, max_side))
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=85)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def queue(text, **opts):
    """Met une question en attente ; elle sera envoyée par la page Chat."""
    ss.pending = {"text": text, **opts}


def stream_answer(conv, bot, body):
    """Envoie la question au backend et affiche la réponse au fil de l'eau."""
    def tokens():
        with api("POST", "/ask/stream", json=body, stream=True, timeout=180) as r:
            for line in r.iter_lines(decode_unicode=True):
                if not line:
                    continue
                ev = json.loads(line)
                if ev["type"] == "sources":
                    bot["sources"] = ev["sources"]
                elif ev["type"] == "token":
                    bot["content"] += ev["content"]
                    yield ev["content"]
                elif ev["type"] == "error":
                    bot["error"] = ev["content"]
                elif ev["type"] == "meta":
                    bot["duration"] = ev["duration"]
                elif ev["type"] == "followups":
                    bot["followups"] = ev["items"]

    try:
        with st.spinner("InfoGuide cherche dans les documents…"):
            gen = tokens()
            first = next(gen, None)
        if first is not None:
            def rest():
                yield first
                yield from gen
            st.write_stream(rest())
        else:
            for _ in gen:
                pass
    except ApiError as e:
        bot["error"] = str(e)
    except Exception as e:
        bot["error"] = f"Erreur : {e}"
    if bot.get("error"):
        st.error(bot["error"])


def run_pending():
    p = ss.pending
    ss.pending = None
    c = cur()
    if p.get("fresh") or not c:
        c = new_conv(p.get("title") or "Nouvelle discussion", p.get("mode"))
    if not p.get("regen"):
        if not c["msgs"]:
            t = p["text"]
            c["title"] = p.get("title") or (t[:52] + "…" if len(t) > 52 else t)
            c["mode"] = p.get("mode")
        um = {"role": "user", "content": p["text"], "time": now_ms()}
        if p.get("mode"):
            um["mode"], um["items"] = p["mode"], p.get("items", [])
        if p.get("image"):
            um["image"] = p["thumb"]
        c["msgs"].append(um)
        render_user(um)
    um = c["msgs"][-1]
    history = [{"role": m["role"], "content": m["content"]} for m in c["msgs"][:-1]
               if m.get("content") and not m.get("error")]
    body = {"question": um["content"], "history": history, "lang": ss.lang, "k": ss.k,
            "followups": ss.followups, "mode": um.get("mode") or "chat", "items": um.get("items") or []}
    if p.get("image"):
        body["image"] = p["image"]
    bot = {"role": "assistant", "content": "", "sources": [], "time": now_ms(),
           "mode": um.get("mode"), "vision": bool(p.get("image"))}
    with st.chat_message("assistant", avatar=str(ASSETS / "orb.png")):
        st.markdown(bot_name(bot), unsafe_allow_html=True)
        stream_answer(c, bot, body)
    c["msgs"].append(bot)
    c["updated"] = now_ms()
    persist(c)
    st.rerun()


def bot_name(m):
    tag = "Comparateur" if m.get("mode") == "compare" else "Vision" if m.get("vision") else ""
    return f'<div class="botname">InfoGuide {f"<span>{tag}</span>" if tag else ""}</div>'


def render_user(m):
    with st.chat_message("user", avatar="🧑‍🎓"):
        if m.get("image"):
            _, im = st.columns([3, 1])
            im.image(base64.b64decode(m["image"].split(",", 1)[1]), width="stretch")
        safe = m["content"].replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        st.markdown(f'<div style="text-align:right"><div class="ububble">{safe}</div></div>', unsafe_allow_html=True)


STOPWORDS = set("""les des une est pour dans avec que qui sur par pas plus son ses aux ces cette sont tes ton
ta mes mon the and for are you your with this that from will can le la de du et en un au il elle on ou si""".split())


def _words(text):
    return {w for w in re.findall(r"[a-zà-ÿ0-9]{4,}", (text or "").lower()) if w not in STOPWORDS}


def user_sources(m):
    """Sources à montrer : seulement les PDF ajoutés par l'utilisateur (la base officielle reste cachée),
    et seulement si la réponse reprend vraiment leur contenu (au moins 3 mots en commun avec l'extrait)."""
    answer = _words(m.get("content"))
    return [x for x in (m.get("sources") or [])
            if x.get("user_doc") and len(_words(x.get("extrait")) & answer) >= 3]


def doc_url(name, page=None):
    """Lien vers un PDF ; pour un PDF ajouté, le jeton de session prouve qu'on en est le propriétaire."""
    url = f"{PUBLIC_API}/documents/{requests.utils.quote(name)}" + (f"?t={ss.token}" if ss.get("token") else "")
    return url + (f"#page={page}" if page else "")


def sources_html(sources):
    chips = "".join(
        f'<a class="src" href="{doc_url(s["source"], s["page"])}" target="_blank" '
        f'title="{s.get("extrait", "").replace(chr(34), "")}"><b>{k + 1}</b>{s["source"].removesuffix(".pdf")} · p.{s["page"]}</a>'
        for k, s in enumerate(sources))
    return f'<div class="srcs">{chips}</div>'


def on_feedback(cid, i, key):
    c = next(x for x in ss.convs if x["id"] == cid)
    m = c["msgs"][i]
    v = ss.get(key)
    m["rating"] = None if v is None else (1 if v == 1 else -1)
    persist(c)
    if m["rating"]:
        try:
            api("POST", "/feedback", json={"question": c["msgs"][i - 1]["content"] if i else "",
                                           "answer": m["content"], "rating": m["rating"]})
        except ApiError:
            pass
        st.toast("Merci pour ton retour 💙" if m["rating"] == 1 else "Merci, je vais m'améliorer 🙏")


def on_followup(key):
    v = ss.get(key)
    if v:
        ss[key] = None
        queue(v)


def sources_detail(sources):
    rows = []
    for k, x in enumerate(sources):
        url = doc_url(x["source"], x["page"])
        extrait = (x.get("extrait") or "").replace("<", "&lt;").replace(">", "&gt;")
        rows.append(f'<div class="xsrc"><a href="{url}" target="_blank">[{k + 1}] {x["source"]} · page {x["page"]} ↗</a>'
                    f'<p>« {extrait} »</p></div>')
    return "".join(rows)


LATEX_SUBS = [(r"\\(?:text|mathrm|textbf|mathbf)\{([^{}]*)\}", r"\1"),
              (r"\\frac\{([^{}]*)\}\{([^{}]*)\}", r"(\1) / (\2)"),
              (r"\\times", "×"), (r"\\cdot", "·"), (r"\\approx", "≈"), (r"\\leq?", "≤"), (r"\\geq?", "≥"),
              (r"\\[,;! ]", " "), (r"\\%", "%")]


def plain_math(expr: str) -> str:
    """Formule LaTeX → texte lisible : \\frac{a}{b} → (a) / (b), \\text{x} → x…"""
    for pat, rep in LATEX_SUBS:
        expr = re.sub(pat, rep, expr)
    return re.sub(r"\s+", " ", expr.replace("{", "").replace("}", "")).strip()


def tidy(text: str) -> str:
    """Affichage : <br> → « ; » et formules LaTeX \\[…\\] / \\(…\\) / $$…$$ → texte simple en `code`."""
    text = re.sub(r"\s*<br\s*/?>\s*", " ; ", text, flags=re.I)
    text = re.sub(r"\\\[(.+?)\\\]|\$\$(.+?)\$\$",
                  lambda m: "\n\n`" + plain_math(m.group(1) or m.group(2)) + "`\n\n", text, flags=re.S)
    return re.sub(r"\\\((.+?)\\\)", lambda m: "`" + plain_math(m.group(1)) + "`", text)


def render_bot(c, i, m, last):
    with st.chat_message("assistant", avatar=str(ASSETS / "orb.png")):
        st.markdown(bot_name(m), unsafe_allow_html=True)
        if m.get("error"):
            st.error(m["error"])
        else:
            st.markdown(tidy(m["content"]))
        srcs = user_sources(m)
        if srcs:
            st.markdown('<div class="fulabel">📂 D\'après tes documents</div>' + sources_html(srcs), unsafe_allow_html=True)
        cols = st.columns([1.6, 1.1, 0.45, 0.45, 3], vertical_alignment="center", gap="small")
        when = datetime.fromtimestamp(m["time"] / 1000).strftime("%H:%M")
        dur = f" · ⚡ {m['duration']} s" if m.get("duration") else ""
        cols[0].markdown(f'<span class="meta">{when}{dur}</span>', unsafe_allow_html=True)
        key = f"fb_{c['id']}_{i}"
        if key not in ss and m.get("rating"):
            ss[key] = 1 if m["rating"] == 1 else 0
        with cols[1]:
            st.feedback("thumbs", key=key, on_change=on_feedback, args=(c["id"], i, key))
        with cols[2].popover("", icon=":material/content_copy:", help="Copier la réponse"):
            st.caption("Clique sur l'icône de copie en haut à droite du bloc 👇")
            st.code(m.get("content") or "", language="markdown", wrap_lines=True)
        if last and cols[3].button("", icon=":material/refresh:", key=f"regen_{c['id']}", help="Régénérer la réponse"):
            c["msgs"].pop()
            queue(c["msgs"][-1]["content"], regen=True)
            st.rerun()
        if srcs:
            with st.expander(f"📄 Voir les {len(srcs)} extraits de tes documents"):
                st.markdown(sources_detail(srcs), unsafe_allow_html=True)
        if last and m.get("followups"):
            fk = f"fu_{c['id']}_{i}"
            st.pills("Pour aller plus loin", m["followups"], key=fk, on_change=on_followup, args=(fk,))


def export_md(c):
    out = f"# {c['title']}\n\n_Exporté depuis InfoGuide le {datetime.now():%d/%m/%Y %H:%M}_\n\n"
    for m in c["msgs"]:
        out += (f"### 🧑‍🎓 Toi\n{m['content']}\n\n" if m["role"] == "user"
                else f"### 🤖 InfoGuide\n{m.get('content') or m.get('error', '')}\n\n")
        if user_sources(m):
            out += "> D'après tes documents : " + " · ".join(f"{s['source']} p.{s['page']}" for s in user_sources(m)) + "\n\n"
    return out


def export_html(c):
    import html
    rows = "".join(
        f'<div class="m {m["role"]}"><div class="w">{"Toi" if m["role"] == "user" else "InfoGuide"}</div>'
        f'<div>{html.escape(m.get("content") or m.get("error", "")).replace(chr(10), "<br>")}</div></div>' for m in c["msgs"])
    return f"""<!DOCTYPE html><html lang="fr"><meta charset="utf-8"><title>{html.escape(c['title'])}</title>
<style>body{{font-family:system-ui,sans-serif;max-width:780px;margin:30px auto;color:#111;line-height:1.6}}
h1{{border-bottom:3px solid #6d6cf7;padding-bottom:8px}}.m{{margin:16px 0}}.w{{font-size:11px;font-weight:800;
text-transform:uppercase;letter-spacing:1px;color:#3b82f6}}.user .w{{color:#ff7a3d}}</style>
<h1>🧭 {html.escape(c['title'])}</h1>{rows}<p style="color:#888;font-size:12px">Généré par InfoGuide · {datetime.now():%d/%m/%Y %H:%M}
— Ctrl+P puis « Enregistrer en PDF »</p></html>"""


# =====================================================
# 📄 PAGES
# =====================================================
def can_upload():
    h = health() or {}
    return not h.get("upload_admin_only") or bool(ss.user and ss.user.get("is_admin"))


def offline_card():
    st.markdown('<div class="offcard"><div class="bigorb" style="width:60px;height:60px"></div>'
                '<h3>Le backend ne répond pas</h3><p>InfoGuide a besoin de son API pour répondre. '
                'Lance-la dans un autre terminal, depuis le dossier du projet :</p></div>', unsafe_allow_html=True)
    _, mid, _ = st.columns([1, 2, 1])
    with mid:
        st.code("uvicorn back.backend:app --reload", language="bash")
        if st.button("Réessayer", icon=":material/refresh:", type="primary", width="stretch"):
            health.clear()
            st.rerun()


def page_chat():
    if not health():
        offline_card()
        return
    c = cur()
    has_msgs = bool(c and c["msgs"])

    # ----- Saisie (fichiers + micro acceptés) -----
    prompt = st.chat_input("Demande-moi n'importe quoi sur les études en informatique…", accept_file=True,
                           file_type=["png", "jpg", "jpeg", "webp"] + (["pdf"] if can_upload() else []),
                           accept_audio=True, key="chat_in")
    if prompt and not ss.pending:
        text = (prompt.text or "").strip()
        opts = {}
        audio = getattr(prompt, "audio", None)
        if audio is not None:
            try:
                lang = ss.lang if ss.lang in ("fr", "en", "ar") else None
                r = api("POST", f"/transcribe?filename=voice.wav{f'&lang={lang}' if lang else ''}",
                        data=audio.getvalue(), headers={"Content-Type": "application/octet-stream"})
                text = (text + " " + r["text"]).strip()
                st.toast(f"🎤 « {r['text'][:60]} »")
            except ApiError as e:
                st.error(f"Dictée : {e}")
        for f in getattr(prompt, "files", []) or []:
            # Un fichier déjà envoyé peut revenir avec le message suivant : on ne l'envoie qu'une fois
            # (même nom et même taille = même fichier, même si Streamlit lui donne un nouvel identifiant).
            fid = f"{f.name}-{f.size}"
            if fid in ss.sent_files:
                st.toast(f"« {f.name} » a déjà été envoyé : je ne le renvoie pas.", icon="ℹ️")
                continue
            ss.sent_files.add(fid)
            if f.type == "application/pdf" or f.name.lower().endswith(".pdf"):
                try:
                    j = api("POST", f"/upload?filename={requests.utils.quote(f.name)}", data=f.getvalue(),
                            headers={"Content-Type": "application/octet-stream"}, timeout=300)
                    st.toast(f"✅ {j['name']} ajouté à tes documents ({j['chunks']} extraits)")
                except ApiError as e:
                    st.error(str(e))
            else:
                opts = {"image": image_to_data_url(f, 1280), "thumb": image_to_data_url(f, 360)}
                text = text or "Analyse cette image et conseille-moi pour mon orientation."
        if text:
            queue(text, **opts)

    # ----- En-tête -----
    h1, h2 = st.columns([1.6, 2], vertical_alignment="center")
    with h1:
        if has_msgs:
            st.markdown(f'<div class="ptitle" style="font-size:26px">{conv_icon(c)} {c["title"]}</div>', unsafe_allow_html=True)
            st.caption(f"{sum(m['role'] == 'user' for m in c['msgs'])} question(s) · "
                       f"{'☁️ synchronisée' if ss.user else ('💾 sauvegardée sur cet ordinateur' if LOCAL_MODE else '🕒 gardée pendant ta visite')}")
    with h2:
        lcol, sc, e = st.columns([5, 0.75, 0.75], vertical_alignment="center")
        with sc.popover("", icon=":material/tune:", help="Réglages de la réponse"):
            st.markdown("**Réglages**")
            st.slider("Extraits consultés par question", 2, 8, key="k",
                      help="Plus d'extraits = plus de contexte, mais réponse un peu plus lente.")
            st.toggle("Proposer des questions de suivi", key="followups")
            h = health() or {}
            st.caption(f"Modèle : `{h.get('model', '?')}` · Vision : `{h.get('vision_model', '?')}`")
        lang = lcol.segmented_control("Langue", list(LANGS), format_func=LANGS.get, default=ss.lang,
                                   label_visibility="collapsed", key="lang_ctl")
        if lang and lang != ss.lang:
            ss.lang = lang
            st.toast("Behi ! Taw nehki m3ak bel derja 🇹🇳" if lang == "tn" else f"🌐 Langue : {LANGS[lang]}")
        if has_msgs:
            with e.popover("", icon=":material/ios_share:", help="Exporter / partager"):
                st.download_button("Markdown (.md)", export_md(c), f"InfoGuide - {c['title'][:40]}.md",
                                   icon=":material/description:", width="stretch")
                st.download_button("Page imprimable → PDF", export_html(c), f"InfoGuide - {c['title'][:40]}.html",
                                   mime="text/html", icon=":material/print:", width="stretch")
                if LOCAL_MODE and st.button("Créer un lien de partage", icon=":material/link:", width="stretch"):
                    try:
                        j = api("POST", "/share", json={"title": c["title"], "msgs": c["msgs"]})
                        st.code(API + j["url"], language=None)
                    except ApiError as err:
                        st.error(str(err))

    # ----- Accueil -----
    if not has_msgs and not ss.pending:
        left, right = st.columns([1.25, 1], gap="large", vertical_alignment="center")
        with left:
            st.markdown("""<div class="hero"><span class="eyebrow"><b>IA · RAG</b> Basé sur des documents officiels</span>
              <h1>Trouve <span class="grad">ta voie</span><br>en informatique.</h1>
              <p>Matières, universités tunisiennes, débouchés : demande-moi tout. Je m'appuie sur des documents officiels,
              en français, en anglais, en arabe… ou en derja 😉</p></div>""", unsafe_allow_html=True)
            b1, b2 = st.columns(2)
            if b1.button("Faire le quiz d'orientation", icon=":material/explore:", type="primary", width="stretch"):
                st.switch_page(PAGES["quiz"])
            if b2.button("Comparer des écoles", icon=":material/balance:", width="stretch"):
                st.switch_page(PAGES["compare"])
            stt = public_stats() or {}
            n_uni = len(university_details())
            st.markdown(f'''<div class="stats">
              <div class="stat"><i>📄</i><div><b>{stt.get("documents", "–")}</b><small>documents</small></div></div>
              <div class="stat"><i>🏫</i><div><b>{n_uni or "–"}</b><small>établissements</small></div></div>
              <div class="stat"><i>🔎</i><div><b>{stt.get("chunks", "–")}</b><small>extraits</small></div></div>
              <div class="stat"><i>🌍</i><div><b>5</b><small>langues</small></div></div></div>''', unsafe_allow_html=True)
        with right:
            if (ASSETS / "hero.png").exists():
                st.markdown('<div class="photo">', unsafe_allow_html=True)
                st.image(str(ASSETS / "hero.png"), width="stretch")
                st.markdown('</div>', unsafe_allow_html=True)
        st.markdown('<div class="label">Commence par une question</div>', unsafe_allow_html=True)
        starters = [("📚", "Quelles matières vais-je étudier ?"), ("🏫", "Quelles universités en Tunisie ?"),
                    ("💼", "Quels sont les débouchés ?"), ("🐍", "Quels langages de programmation apprendre ?")]
        cols = st.columns(4)
        for k, (em, q) in enumerate(starters):
            if cols[k].button(f"{em}  \n{q}", key=f"starter_{k}", width="stretch"):
                queue(q)
                st.rerun()
        f1, f2 = st.columns(2)
        if f1.button("🧭  \nQuiz d'orientation · 7 questions pour trouver ta spécialité", key="feat_quiz", width="stretch"):
            st.switch_page(PAGES["quiz"])
        if f2.button("⚖️  \nComparateur · tableau côte à côte de 2 à 4 écoles", key="feat_cmp", width="stretch"):
            st.switch_page(PAGES["compare"])

    # ----- Messages -----
    if has_msgs:
        n = len(c["msgs"])
        for i, m in enumerate(c["msgs"]):
            if m["role"] == "user":
                render_user(m)
            else:
                render_bot(c, i, m, last=(i == n - 1 and not ss.pending))
    if ss.pending:
        run_pending()


QUIZ = [
    ("Qu'est-ce qui te fait vibrer le plus ?", ["🎨 Créer des applis et des sites", "📊 Faire parler les données",
                                                "🛡️ Protéger des systèmes", "🤖 Comprendre et créer de l'IA",
                                                "🌐 Faire tourner réseaux et serveurs"]),
    ("Ta relation avec les maths ?", ["😍 J'adore, c'est mon terrain", "🙂 Ça va, sans plus", "😬 Pas trop mon truc"]),
    ("Tu préfères travailler…", ["🎧 Seul(e), concentré(e)", "🤝 En équipe", "🗣️ Au contact des clients",
                                 "🚀 En mode start-up"]),
    ("Ton point fort ?", ["💡 La créativité", "🧩 La logique", "📋 L'organisation", "🔍 La curiosité"]),
    ("Ta section au bac ?", ["➗ Mathématiques", "🧪 Sciences expérimentales", "💻 Sciences informatiques",
                             "⚙️ Technique", "📈 Économie & gestion"]),
    ("Établissement public ou privé ?", ["🏛️ Public", "🏢 Privé", "🤷 Peu importe"]),
    ("Où te vois-tu dans 5 ans ?", ["🇹🇳 En Tunisie, dans une grande entreprise", "✈️ À l'étranger",
                                    "🏠 Freelance / télétravail", "🦄 À la tête de ma start-up"]),
]


def quiz_report_html(r):
    import html
    e = html.escape
    specs = "".join(f'<div class="s"><b>{e(str(x.get("nom", "")))}</b><span>{int(x.get("score", 0) or 0)}%</span>'
                    f'<div class="bar"><i style="width:{int(x.get("score", 0) or 0)}%"></i></div>'
                    f'<small>{e(str(x.get("pourquoi", "")))}</small></div>' for x in r.get("specialites", []))
    unis = "".join(f'<li><b>{e(str(u.get("nom", "")))}</b> — {e(str(u.get("pourquoi", "")))}</li>' for u in r.get("universites", []))

    def lst(items):
        return "".join(f"<li>{e(str(i))}</li>" for i in items)

    answers = "".join(f"<li>{e(q)} → <b>{e(a)}</b></li>" for q, a in ss.quiz_answers.items())
    return f"""<!DOCTYPE html><html lang="fr"><meta charset="utf-8"><title>Mon profil d'orientation · InfoGuide</title>
<style>body{{font-family:system-ui,sans-serif;max-width:820px;margin:32px auto;color:#141a33;line-height:1.55;padding:0 20px}}
.hd{{padding:28px;border-radius:20px;background:linear-gradient(120deg,#3b82f6,#8b5cf6,#ff7a3d);color:#fff}}
.hd small{{letter-spacing:2px;text-transform:uppercase;font-weight:700;opacity:.85}}.hd h1{{margin:6px 0;font-size:34px}}
h2{{margin-top:28px;font-size:18px;border-bottom:2px solid #eef0fb;padding-bottom:6px}}
.s{{margin:12px 0}}.s span{{float:right;font-weight:800;color:#6d6cf7}}.bar{{height:9px;background:#eef0fb;border-radius:9px;margin:6px 0}}
.bar i{{display:block;height:100%;border-radius:9px;background:linear-gradient(90deg,#3b82f6,#8b5cf6,#ff7a3d)}}
small{{color:#666b85}}.ft{{margin-top:30px;color:#888;font-size:12px}}</style>
<div class="hd"><small>Mon profil d'orientation</small><h1>{e(str(r.get("profil", "")))}</h1><div>{e(str(r.get("resume", "")))}</div></div>
<h2>🎯 Spécialités recommandées</h2>{specs}<h2>🏫 Établissements</h2><ul>{unis}</ul>
<h2>💼 Métiers</h2><ul>{lst(r.get("metiers", []))}</ul><h2>🧠 Compétences à développer</h2><ul>{lst(r.get("competences", []))}</ul>
<h2>✅ Plan d'action</h2><ul>{lst(r.get("conseils", []))}</ul><h2>📝 Mes réponses</h2><ul>{answers}</ul>
<p class="ft">Généré par InfoGuide le {datetime.now():%d/%m/%Y} · Ctrl+P → « Enregistrer en PDF »</p></html>"""


def page_quiz():
    r = ss.quiz_result
    if r:
        st.markdown(f'<div class="rhero"><div class="bigorb"></div><small>Ton profil</small><h2>{r.get("profil", "")}</h2>'
                    f'<p>{r.get("resume", "")}</p></div>', unsafe_allow_html=True)
        a, b = st.columns(2, gap="medium")
        with a, st.container(border=True):
            st.markdown("#### 🎯 Spécialités recommandées")
            for s in r.get("specialites", []):
                sc = max(0, min(100, int(s.get("score", 0) or 0)))
                st.progress(sc / 100, text=f"**{s.get('nom', '')}** · {sc}%")
                st.caption(s.get("pourquoi", ""))
        with b, st.container(border=True):
            st.markdown("#### 🏫 Établissements pour toi")
            st.markdown("".join(f'<div class="uni"><span class="n">{k + 1}</span><div><b>{u.get("nom", "")}</b>'
                                f'<small>{u.get("pourquoi", "")}</small></div></div>'
                                for k, u in enumerate(r.get("universites", []))), unsafe_allow_html=True)
        x, y, z = st.columns(3, gap="medium")
        def pills(items):
            return '<div class="pills">' + "".join(f'<span class="pill">{i}</span>' for i in items) + "</div>"
        with x, st.container(border=True):
            st.markdown("#### 💼 Métiers")
            st.markdown(pills(r.get("metiers", [])), unsafe_allow_html=True)
        with y, st.container(border=True):
            st.markdown("#### 🧠 À développer")
            st.markdown(pills(r.get("competences", [])), unsafe_allow_html=True)
        with z, st.container(border=True):
            st.markdown("#### ✅ Plan d'action")
            st.markdown("".join(f'<div class="check"><i>✓</i>{t}</div>' for t in r.get("conseils", [])),
                        unsafe_allow_html=True)
        st.write("")
        _, b1, b3, b2, _ = st.columns([0.5, 2, 2, 2, 0.5])
        b3.download_button("Télécharger mon profil", quiz_report_html(r), "InfoGuide - mon profil d'orientation.html",
                           mime="text/html", icon=":material/download:", width="stretch")
        if b1.button("En discuter avec InfoGuide", icon=":material/chat:", type="primary", width="stretch"):
            spe = ", ".join(f"{s.get('nom')} ({s.get('score')}%)" for s in r.get("specialites", []))
            queue(f"Mon quiz d'orientation me décrit comme « {r.get('profil')} ». Spécialités conseillées : {spe}. "
                  f"Mes réponses : {' / '.join(ss.quiz_answers.values())}. Explique-moi comment me lancer concrètement.",
                  fresh=True, title=f"Quiz · {r.get('profil')}", mode="quiz")
            st.switch_page(PAGES["chat"])
        if b2.button("Refaire le quiz", icon=":material/refresh:", width="stretch"):
            ss.quiz_step, ss.quiz_answers, ss.quiz_result = 0, {}, None
            st.rerun()
        return

    step = ss.quiz_step
    if step >= len(QUIZ):
        with st.spinner("J'analyse ton profil et je croise avec les documents officiels…"):
            try:
                ss.quiz_result = api("POST", "/quiz", json={"answers": ss.quiz_answers,
                                                             "lang": "fr" if ss.lang == "auto" else ss.lang}, timeout=120)
            except ApiError as e:
                st.error(str(e))
                if st.button("Réessayer"):
                    st.rerun()
                return
        st.rerun()

    if step == 0 and not ss.quiz_answers:
        st.markdown('<div class="rhero"><div class="bigorb"></div><small>Quiz d\'orientation</small>'
                    '<h2>Quelle spécialité est faite pour toi ?</h2><p>7 questions rapides. InfoGuide analyse ton profil et '
                    'te propose des spécialités, des établissements tunisiens et un plan d\'action.</p></div>',
                    unsafe_allow_html=True)
    _, mid, _ = st.columns([1, 6, 1])
    with mid:
        q, opts = QUIZ[step]
        st.progress(step / len(QUIZ))
        st.markdown(f'<div class="qstep">Question {step + 1} / {len(QUIZ)}</div><div class="qtitle">{q}</div>',
                    unsafe_allow_html=True)
        cols = st.columns(2)
        for k, o in enumerate(opts):
            if cols[k % 2].button(o, key=f"qopt_{step}_{k}", width="stretch"):
                ss.quiz_answers[q] = o.split(" ", 1)[1]
                ss.quiz_step += 1
                st.rerun()
        if step and st.button("Précédent", icon=":material/arrow_back:", type="tertiary"):
            ss.quiz_step -= 1
            st.rerun()


MONO_COLORS = ["#3b82f6", "#8b5cf6", "#ff7a3d", "#14b8a6", "#f43f5e", "#eab308", "#06b6d4", "#22c55e"]


def initials(name):
    words = [w for w in name.replace("-", " ").split() if w.lower() not in ("de", "la", "el", "du", "des", "université", "university")]
    return ("".join(w[0] for w in words) if len(words) > 1 else (words[0] if words else name)[:2]).upper()[:3]


def short_name(n):
    return n.replace("Université de la ", "").replace("Université de ", "").replace(" University", "")


def on_pick(name, key):
    if ss[key]:
        if len(ss.cmp_sel) >= 4:
            ss[key] = False
            st.toast("Maximum 4 établissements ✋")
        elif name not in ss.cmp_sel:
            ss.cmp_sel = ss.cmp_sel + [name]
    else:
        ss.cmp_sel = [x for x in ss.cmp_sel if x != name]


def uni_card_html(u, k):
    kind = u.get("type")
    badge = {"Public": '<span class="badge pub">Public</span>', "Privé": '<span class="badge pri">Privé</span>'}.get(
        kind, '<span class="badge na">Type non précisé</span>')
    chips = "".join(f"<span>{x}</span>" for x in (u.get("specialties") or [])[:5]) or "<span>Spécialités non précisées</span>"
    sub = f'<div class="uc-addr">📍 {u["address"]}</div>' if u.get("address") else '<div class="uc-addr">📍 Adresse non précisée</div>'
    color = MONO_COLORS[k % len(MONO_COLORS)]
    return (f'<div class="uc-top"><div class="mono" style="background:{color}">{initials(u["name"])}</div>'
            f'<div><b>{u["name"]}</b>{badge}</div></div>{sub}<div class="chips">{chips}</div>')


def page_compare():
    st.markdown('<div class="ptitle">Compare les <span class="grad">établissements</span></div>'
                '<div class="psub">Sélectionne 2 à 4 écoles. InfoGuide construit un tableau comparatif à partir des '
                'documents officiels, puis te donne son conseil.</div>', unsafe_allow_html=True)
    unis = university_details() or [{"name": n} for n in universities()]
    unis = unis + [{"name": n, "custom": True} for n in ss.cmp_sel if n not in {u["name"] for u in unis}]

    f1, f2 = st.columns([1.2, 2], vertical_alignment="center")
    kind = f1.segmented_control("Type", ["Tous", "Public", "Privé"], default="Tous", key="cmp_kind",
                                label_visibility="collapsed") or "Tous"
    q = f2.text_input("Rechercher", placeholder="🔍  Filtrer par nom, ville ou spécialité (ex : IA, Big Data, Ariana…)",
                      label_visibility="collapsed").strip().lower()

    def visible(u):
        if kind != "Tous" and u.get("type") != kind:
            return False
        hay = " ".join([u["name"], u.get("address") or "", " ".join(u.get("specialties") or [])]).lower()
        return not q or q in hay

    shown = [u for u in unis if visible(u)]
    if not shown:
        st.info("Aucun établissement ne correspond à ce filtre.")
    cols = st.columns(3, gap="medium")
    for k, u in enumerate(shown):
        idx = unis.index(u)
        with cols[k % 3]:
            with st.container(key=f"uc_{idx}"):
                st.markdown(uni_card_html(u, idx), unsafe_allow_html=True)
                ck = f"pick_{idx}"
                if ck not in ss:
                    ss[ck] = u["name"] in ss.cmp_sel
                st.checkbox("Ajouter à la comparaison", key=ck, on_change=on_pick, args=(u["name"], ck))

    a, b = st.columns([4, 1], vertical_alignment="bottom")
    other = a.text_input("Autre établissement", placeholder="Un établissement absent de la liste ? (ex : INSAT, ENSI, SUP'COM)")
    if b.button("Ajouter", icon=":material/add:", width="stretch") and other.strip():
        if other.strip() not in ss.cmp_sel and len(ss.cmp_sel) < 4:
            ss.cmp_sel = ss.cmp_sel + [other.strip()]
            ss[f"pick_{len(unis)}"] = True
        st.rerun()

    sel = ss.cmp_sel
    with st.container(border=True):
        x, y = st.columns([4, 1.4], vertical_alignment="center")
        x.markdown(("**Sélection :** " + " · ".join(f"**{n}**" for n in sel)) if sel else
                   "<span class='meta'>Coche 2 à 4 établissements pour lancer la comparaison</span>", unsafe_allow_html=True)
        if y.button(f"Comparer ({len(sel)})", icon=":material/balance:", type="primary", width="stretch",
                    disabled=len(sel) < 2):
            items = list(sel)
            queue(f"Compare {', '.join(items[:-1])} et {items[-1]} pour des études d'ingénierie informatique.",
                  fresh=True, mode="compare", items=items, title=" vs ".join(map(short_name, items)))
            st.switch_page(PAGES["chat"])


def delete_doc(name):
    try:
        api("DELETE", f"/documents/{requests.utils.quote(name)}")
        st.toast(f"🗑️ {name} supprimé")
    except ApiError as e:
        st.toast(f"❌ {e}")


def page_docs():
    st.markdown('<div class="ptitle">Mes <span class="grad">documents</span></div>'
                '<div class="psub">Ajoute tes propres PDF (cours, brochure d\'une école, programme…) : '
                'InfoGuide les découpe, les indexe et s\'en sert aussi pour te répondre, avec les pages en source.</div>',
                unsafe_allow_html=True)
    try:
        docs = api("GET", "/documents?mine=true")["documents"]
    except ApiError as e:
        st.error(str(e))
        return

    # ----- Ajout -----
    if can_upload():
        with st.container(border=True):
            up = st.file_uploader("Ajouter un PDF", type=["pdf"], label_visibility="collapsed",
                                  key=f"doc_up_{ss.get('doc_up_n', 0)}")
            if up and st.button("Ajouter à mes documents", icon=":material/upload:", type="primary"):
                with st.spinner("Lecture et indexation du PDF…"):
                    try:
                        j = api("POST", f"/upload?filename={requests.utils.quote(up.name)}", data=up.getvalue(),
                                headers={"Content-Type": "application/octet-stream"}, timeout=300)
                        st.toast(f"✅ {j['name']} ajouté ({j['chunks']} extraits)")
                        ss.doc_up_n = ss.get("doc_up_n", 0) + 1      # vide la zone d'ajout
                        st.rerun()
                    except ApiError as e:
                        st.error(str(e))
        if not ss.user:
            st.caption("💡 Connecte-toi pour retrouver tes documents sur tous tes appareils.")
    else:
        st.info("🔒 Sur la démo en ligne, l'ajout de documents est réservé à l'administrateur.")

    # ----- Liste -----
    if not docs:
        st.markdown('<div class="offcard" style="border-color:var(--line);background:#0f1329">'
                    '<div style="font-size:40px">📂</div><h3>Aucun document pour l\'instant</h3>'
                    '<p>Les documents que tu ajoutes apparaîtront ici. Tu pourras ensuite poser des questions dessus '
                    'dans le chat.</p></div>', unsafe_allow_html=True)
        return
    m = st.columns(3)
    m[0].metric("Mes documents", len(docs))
    m[1].metric("Pages", sum(x["pages"] or 0 for x in docs))
    m[2].metric("Extraits indexés", sum(x["chunks"] for x in docs))
    st.write("")
    cols = st.columns(3, gap="medium")
    for k, x in enumerate(docs):
        added = datetime.fromtimestamp(x["added"]).strftime("%d/%m/%Y") if x.get("added") else ""
        pages = x["pages"] or 0
        pages_txt = f"{pages} page{'s' if pages > 1 else ''}"
        chunks_txt = f"{x['chunks']} extrait{'s' if x['chunks'] > 1 else ''}"
        with cols[k % 3]:
            st.markdown(
                f'<a class="doc" href="{doc_url(x["name"])}" target="_blank"><span class="ic">PDF</span>'
                f'<b>{x["name"].removesuffix(".pdf")}</b><span>{pages_txt}</span><span>{chunks_txt}</span>'
                f'<span>{x["size_kb"]} Ko</span><span>📅 {added}</span></a>', unsafe_allow_html=True)
            with st.popover("Supprimer", icon=":material/delete:", width="stretch"):
                st.markdown(f"Supprimer **{x['name']}** ? InfoGuide ne s'en servira plus pour répondre.")
                if st.button("Oui, supprimer", key=f"del_doc_{k}", type="primary", width="stretch"):
                    delete_doc(x["name"])
                    st.rerun()


LANG_LABELS = {"auto": "Auto", "fr": "Français", "en": "English", "ar": "العربية", "tn": "Derja"}
MODE_LABELS = {"chat": "💬 Chat", "compare": "⚖️ Comparateur", "quiz": "🧭 Quiz", "vision": "🖼️ Image"}


def page_admin():
    if not (ss.user and ss.user.get("is_admin")):
        st.markdown('<div class="rhero"><div class="bigorb"></div><h2>Espace administrateur</h2>'
                    '<p>Connecte-toi avec le compte administrateur (le premier compte créé).</p></div>', unsafe_allow_html=True)
        _, b, _ = st.columns([2, 1, 2])
        if b.button("Se connecter", type="primary", width="stretch"):
            account_dialog()
        return
    t, r = st.columns([4, 1], vertical_alignment="bottom")
    t.markdown('<div class="ptitle">Tableau de <span class="grad">bord</span></div>'
               '<div class="psub">Usage de l\'assistant, qualité des réponses et évaluation du pipeline RAG.</div>',
               unsafe_allow_html=True)
    if r.button("Actualiser", icon=":material/refresh:", width="stretch"):
        st.rerun()
    try:
        s = api("GET", "/admin/stats")
    except ApiError as e:
        st.error(str(e))
        return
    k = st.columns(4)
    k[0].metric("Questions", s["questions"], f"{s['questions_24h']} sur 24 h", delta_color="off", delta_arrow="off")
    k[1].metric("Utilisateurs", s["users"], f"{s['conversations']} discussions", delta_color="off", delta_arrow="off")
    k[2].metric("Latence moyenne", f"{s['avg_latency']} s", f"{s['errors']} erreur(s)", delta_color="off", delta_arrow="off")
    tot = s["likes"] + s["dislikes"]
    k[3].metric("Satisfaction", f"{round(100 * s['likes'] / tot)} %" if tot else "—",
                f"{s['likes']} 👍 · {s['dislikes']} 👎", delta_color="off", delta_arrow="off")
    a, b = st.columns([2, 1], gap="medium")
    with a, st.container(border=True):
        st.markdown("#### Questions · 14 derniers jours")
        days = pd.DataFrame(s["per_day"])
        today = datetime.now()
        days["Jour"] = [datetime.strptime(f"{d}/{today.year - (int(d[3:5]) > today.month)}", "%d/%m/%Y") for d in days["day"]]
        st.area_chart(days.set_index("Jour")[["n"]].rename(columns={"n": "Questions"}), color="#8b5cf6", height=230)
    with b, st.container(border=True):
        st.markdown("#### Langues")
        df = pd.DataFrame(s["langs"] or [{"lang": "—", "n": 0}])
        df["lang"] = df["lang"].map(lambda x: LANG_LABELS.get(x, x))
        st.bar_chart(df.set_index("lang"), y="n", color="#3b82f6", height=230, horizontal=True)
    x, y, z = st.columns(3, gap="medium")
    for col, title, rows, lab in ((x, "Fonctionnalités", s["modes"], "mode"), (y, "Documents cités", s["top_sources"], "source"),
                                  (z, "Questions fréquentes", s["top_questions"], "q")):
        with col, st.container(border=True):
            st.markdown(f"#### {title}")
            if rows:
                df = pd.DataFrame(rows)
                if lab == "mode":
                    df["mode"] = df["mode"].map(lambda v: MODE_LABELS.get(v, v))
                st.dataframe(df.rename(columns={lab: title, "n": "Nb"}), hide_index=True, width="stretch",
                             column_config={"Nb": st.column_config.ProgressColumn("Nb", format="%d", min_value=0,
                                                                                  max_value=int(df["n"].max()))})
            else:
                st.caption("Pas encore de données")
    with st.container(border=True):
        e1, e2 = st.columns([4, 1.3], vertical_alignment="center")
        e1.markdown("#### 📏 Évaluation du RAG")
        ev = s.get("eval")
        try:
            state = api("GET", "/admin/eval/status")
        except ApiError:
            state = {"running": False}
        if e2.button("Lancer l'évaluation", icon=":material/play_arrow:", type="primary", width="stretch",
                     disabled=state.get("running")):
            try:
                state = api("POST", "/admin/eval?background=true")
            except ApiError as err:
                st.error(str(err))
        if state.get("running"):
            # L'évaluation tourne côté serveur : on affiche l'avancement jusqu'à la fin (on peut quitter la page).
            st.caption("Évaluation en cours : avec le quota gratuit de Groq, compte 5 à 15 minutes. "
                       "Tu peux changer de page, elle continue sur le serveur.")
            bar = st.progress(0.0, text="Préparation…")
            while state.get("running"):
                n = state.get("total") or 1
                bar.progress(min(state.get("done", 0) / n, 1.0), text=f"Question {state.get('done', 0)} / {state.get('total') or '…'}")
                time.sleep(3)
                try:
                    state = api("GET", "/admin/eval/status")
                except ApiError:
                    break
            if state.get("error"):
                st.error(f"L'évaluation a échoué : {state['error']}")
            else:
                st.toast("✅ Évaluation terminée")
                st.rerun()
        if not ev:
            st.caption("Aucune évaluation pour l'instant. Lance-la pour mesurer la qualité du RAG (eval/testset.json).")
        else:
            sm = ev["summary"]
            st.caption(f"Dernière exécution : {datetime.fromtimestamp(ev['ts']):%d/%m/%Y %H:%M} · {sm['n']} questions · top-{sm['k']}")
            m = st.columns(4)
            m[0].metric("Hit@k", f"{sm['hit_rate']:.0%}", "bonne source retrouvée", delta_color="off", delta_arrow="off")
            m[1].metric("MRR", sm["mrr"], "rang moyen inverse", delta_color="off", delta_arrow="off")
            m[2].metric("Mots-clés", f"{sm['keyword_recall']:.0%}", "couverture", delta_color="off", delta_arrow="off")
            m[3].metric("Note du juge", f"{sm['judge_avg']}/5" if sm["judge_avg"] else "—", f"latence {sm['latency_avg']} s",
                        delta_color="off", delta_arrow="off")
            if sm.get("errors"):
                first = next((r["answer"] for r in ev.get("rows", []) if r.get("error")), "")
                st.warning(f"{sm['errors']} question(s) sans réponse du modèle : les mots-clés et la note du juge sont "
                           "faussés. Si le message parle de **tokens per day (TPD)**, le quota du jour est épuisé : "
                           "relance demain. S'il parle de **per minute**, relance dans une minute.")
                if sm.get("daily_quota"):
                    st.error("Quota de tokens du jour épuisé chez Groq : les réponses n'ont pas pu être générées. "
                             "Les chiffres de recherche (Hit@k, MRR, tableaux) restent valables. Relance demain.")
                if first:
                    st.caption(first[:400])
            abl = ev.get("ablation") or {}
            if "direct" in abl:
                names = {"dense": "Embeddings seuls", "bm25": "BM25 seul", "hybrid": "Hybride (RRF)"}
                titles = {"direct": "Questions directes (mêmes mots que les PDF)", "paraphrase": "Questions reformulées"}
                for col, kind in zip(st.columns(2), ("direct", "paraphrase"), strict=False):
                    data = abl.get(kind)
                    if not data:
                        continue
                    col.markdown(f"**{titles[kind]}** · {data['_n']} questions · top-{data['_k']}")
                    ab = pd.DataFrame([{"Stratégie": names[m], "Hit@k": data[m]["hit_rate"], "MRR": data[m]["mrr"],
                                        "ms": data[m]["ms_per_query"]} for m in ("dense", "bm25", "hybrid")])
                    col.dataframe(ab, hide_index=True, width="stretch", column_config={
                        "Hit@k": st.column_config.ProgressColumn("Hit@k", min_value=0, max_value=1, format="percent"),
                        "MRR": st.column_config.ProgressColumn("MRR", min_value=0, max_value=1, format="%.3f")})
                st.markdown("**Détail par question**")
            df = pd.DataFrame(ev["rows"])[["question", "expected", "hit", "keyword_recall", "judge", "latency"]]
            st.dataframe(df, hide_index=True, width="stretch", column_config={
                "question": "Question", "expected": "Source attendue",
                "hit": st.column_config.CheckboxColumn("Trouvée"),
                "keyword_recall": st.column_config.ProgressColumn("Mots-clés", min_value=0, max_value=1, format="percent"),
                "judge": st.column_config.NumberColumn("Juge /5"), "latency": st.column_config.NumberColumn("Latence (s)")})


def page_about():
    st.markdown('<div class="ptitle">Comment fonctionne <span class="grad">InfoGuide</span> ?</div>'
                '<div class="psub">Un assistant d\'orientation qui répond uniquement à partir de documents officiels, '
                'et qui montre toujours ses sources. Voici ce qui se passe quand tu poses une question.</div>',
                unsafe_allow_html=True)
    steps = [("Recherche hybride", "Ta question est comparée aux documents de deux façons : par le sens (embeddings + ChromaDB) "
              "et par les mots-clés (BM25). Les deux classements sont fusionnés (Reciprocal Rank Fusion)."),
             ("Contexte + mémoire", "Les meilleurs extraits sont envoyés au modèle avec l'historique de la discussion. "
              "Une relance courte comme « et à l'étranger ? » est comprise."),
             ("Réponse ancrée", "Le modèle (Groq) doit s'appuyer sur ces extraits, dire quand l'information manque "
              "et ne jamais inventer d'adresse ni de chiffre."),
             ("Réponse + suivi", "La réponse arrive mot par mot, puis trois questions pour aller plus loin. "
              "Si elle vient de tes propres PDF, les pages utilisées sont indiquées.")]
    cols = st.columns(4, gap="medium")
    for k, (t, d) in enumerate(steps):
        cols[k].markdown(f'<div class="step"><div class="n">{k + 1}</div><b>{t}</b><p>{d}</p></div>', unsafe_allow_html=True)

    st.markdown('<div class="label">Architecture</div>', unsafe_allow_html=True)
    st.graphviz_chart("""
digraph G {
  rankdir=LR; bgcolor="transparent"; pad=0.3; nodesep=0.35; ranksep=0.55;
  node [shape=box style="rounded,filled" fontname="Helvetica" fontsize=11 color="#3a4180" fillcolor="#11152c" fontcolor="#eef0fb" penwidth=1.2 margin="0.18,0.1"];
  edge [color="#6d6cf7" fontname="Helvetica" fontsize=9 fontcolor="#8a90b4" arrowsize=0.7];
  ui  [label="Streamlit\\n(interface)" fillcolor="#1e2a5a"];
  api [label="FastAPI\\nstreaming · auth · admin" fillcolor="#1e2a5a"];
  pdf [label="PDF officiels" shape=folder];
  split [label="Découpage\\n800 / 120"];
  dense [label="Embeddings multilingues\\n+ ChromaDB"];
  bm25 [label="BM25\\nmots-clés"];
  rrf [label="Fusion RRF\\n(+ re-ranking)" fillcolor="#2a1f4a"];
  llm [label="Groq\\nGPT-OSS · Llama 4 Vision · Whisper" fillcolor="#3a2318"];
  db  [label="SQLite\\ncomptes · historique · logs" shape=cylinder];
  ui -> api [label="NDJSON"];
  pdf -> split -> dense; split -> bm25;
  api -> rrf; dense -> rrf; bm25 -> rrf;
  api -> llm [label="contexte + historique"];
  api -> db [dir=both];
}""", width="stretch")

    a, b = st.columns([1.3, 1], gap="large")
    with a:
        st.markdown('<div class="label">Technologies</div>', unsafe_allow_html=True)
        st.markdown('<div class="stack">' + "".join(f"<span>{t}</span>" for t in [
            "🐍 Python 3.10", "⚡ FastAPI", "🦜 LangChain", "🗄️ ChromaDB", "🔤 Sentence-Transformers", "📑 BM25",
            "🚀 Groq", "🧠 GPT-OSS", "👁️ Llama 4 Vision", "🎤 Whisper", "🎈 Streamlit", "🗃️ SQLite", "🐳 Docker",
            "✅ Pytest · Ruff · GitHub Actions"]) + "</div>", unsafe_allow_html=True)
        stt, h = public_stats() or {}, health() or {}
        st.markdown('<div class="label">En direct</div>', unsafe_allow_html=True)
        m = st.columns(3)
        m[0].metric("Documents", stt.get("documents", "–"))
        m[1].metric("Extraits indexés", stt.get("chunks", "–"))
        m[2].metric("Questions posées", stt.get("questions", "–"))
        st.caption(f"Modèle actif : `{h.get('model', 'hors ligne')}`")
    with b:
        st.markdown('<div class="label">Auteur</div>', unsafe_allow_html=True)
        st.markdown(f'''<div class="author"><div class="av">{AUTHOR[0]}</div><div><b>{AUTHOR}</b>
          <small>Cycle ingénieur Data Science &amp; IA · 4e année</small><br>
          <a href="{GITHUB_URL}" target="_blank">GitHub</a><a href="{LINKEDIN_URL}" target="_blank">LinkedIn</a>
          <a href="{REPO_URL}" target="_blank">⭐ Code source</a></div></div>''', unsafe_allow_html=True)
        st.markdown('<div class="label">Limites</div>', unsafe_allow_html=True)
        st.markdown("- Les réponses ne valent que ce que valent les documents indexés : vérifie les informations importantes "
                    "auprès des établissements.\n- La base couvre surtout le cycle ingénieur en informatique en Tunisie.")


def footer():
    st.markdown(f'''<div class="foot"><span>🧭 InfoGuide {VERSION} · réalisé par <b>{AUTHOR}</b></span>
      <span><a href="{REPO_URL}" target="_blank">Code source</a> · <a href="{GITHUB_URL}" target="_blank">GitHub</a> ·
      <a href="{LINKEDIN_URL}" target="_blank">LinkedIn</a></span></div>''', unsafe_allow_html=True)


# =====================================================
# 🧭 NAVIGATION + SIDEBAR (historique)
# =====================================================
PAGES = {
    "chat": st.Page(page_chat, title="Chat", icon=":material/forum:", default=True),
    "quiz": st.Page(page_quiz, title="Quiz d'orientation", icon=":material/explore:", url_path="quiz"),
    "compare": st.Page(page_compare, title="Comparateur", icon=":material/balance:", url_path="comparateur"),
    "docs": st.Page(page_docs, title="Mes documents", icon=":material/folder_open:", url_path="documents"),
    "about": st.Page(page_about, title="À propos", icon=":material/info:", url_path="a-propos"),
}
if ss.user and ss.user.get("is_admin"):          # l'onglet Admin n'existe que pour l'administrateur
    PAGES["admin"] = st.Page(page_admin, title="Admin", icon=":material/monitoring:", url_path="admin")

nav = st.navigation(list(PAGES.values()), position="top")

with st.sidebar:
    st.markdown('<div class="brand"><div class="orb"></div><div><b>InfoGuide</b>'
                '<small>Ta boussole en informatique</small></div></div>', unsafe_allow_html=True)
    if st.button("Nouvelle discussion", icon=":material/add:", key="new_chat", width="stretch"):
        new_conv()
        ss.pending = None
        st.switch_page(PAGES["chat"])
    q = st.text_input("Rechercher", placeholder="🔍  Rechercher…", label_visibility="collapsed").strip().lower()

    convs = [c for c in ss.convs if c["msgs"] and (not q or q in c["title"].lower()
             or any(q in (m.get("content") or "").lower() for m in c["msgs"]))]
    convs.sort(key=lambda c: (not c.get("pinned"), -c["updated"]))
    if not convs:
        st.caption("🔍 Aucun résultat." if q else "🗂️ Ton historique apparaîtra ici. Commence par poser une question !")
    last_group = None
    for c in convs:
        g = group_of(c)
        if g != last_group:
            st.markdown(f'<div class="hgroup">{g}</div>', unsafe_allow_html=True)
            last_group = g
        box = st.container(key="active_conv") if c["id"] == ss.current else st.container()
        with box:
            a, b = st.columns([6, 1], gap="small", vertical_alignment="center")
            if a.button(f"{conv_icon(c)}  {c['title']}", key=f"conv_{c['id']}", width="stretch"):
                ss.current, ss.pending = c["id"], None
                st.switch_page(PAGES["chat"])
            with b.popover("", icon=":material/more_vert:"):
                if st.button("Désépingler" if c.get("pinned") else "Épingler", icon=":material/push_pin:",
                             key=f"pin_{c['id']}", width="stretch"):
                    c["pinned"] = not c.get("pinned")
                    persist(c)
                    st.rerun()
                if st.button("Renommer", icon=":material/edit:", key=f"ren_{c['id']}", width="stretch"):
                    rename_dialog(c["id"])
                if st.button("Supprimer", icon=":material/delete:", key=f"del_{c['id']}", width="stretch"):
                    delete_conv(c["id"])
                    st.rerun()

    st.divider()
    h = health()
    if h:
        st.markdown(f'<div class="status-pill"><span class="dot"></span>En ligne · <code>{h["model"].split("/")[-1]}</code></div>',
                    unsafe_allow_html=True)
    else:
        st.markdown('<div class="status-pill"><span class="dot off"></span>Backend hors ligne</div>', unsafe_allow_html=True)
    st.write("")
    if ss.user:
        st.markdown(f'<div class="usercard"><div class="av">{ss.user["name"][0].upper()}</div><div><b>{ss.user["name"]}</b>'
                    f'<small>{"👑 Admin · " if ss.user["is_admin"] else ""}☁️ Historique synchronisé</small></div></div>',
                    unsafe_allow_html=True)
        if st.button("Se déconnecter", icon=":material/logout:", width="stretch"):
            try:
                api("POST", "/auth/logout")
            except ApiError:
                pass
            ss.token = ss.user = None
            save_session()
            load_convs()
            ss.current = None
            st.rerun()
    else:
        where = "reste sur cet ordinateur" if LOCAL_MODE else "est gardé pendant ta visite"
        st.markdown(f'<div class="guest"><b>Mode invité</b>Ton historique {where}. '
                    'Crée un compte pour le retrouver partout.</div>', unsafe_allow_html=True)
        if st.button("Se connecter", icon=":material/login:", type="primary", width="stretch"):
            account_dialog()

if not health() and nav.title not in ("Chat", "À propos"):
    st.markdown('<div class="offline">🔴 <b>Le backend ne répond pas.</b> Lance-le dans un autre terminal : '
                '<code>uvicorn back.backend:app --reload</code></div>', unsafe_allow_html=True)

nav.run()
if nav.title != "Chat":
    footer()
