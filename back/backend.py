# =====================================================
# 🎓 InfoGuide — Backend (FastAPI + RAG hybride + Groq)
# =====================================================
# Lancer (depuis le dossier du projet) :  uvicorn back.backend:app --reload
# Puis ouvrir : http://127.0.0.1:8000        Docs API : http://127.0.0.1:8000/docs
# =====================================================
from dotenv import load_dotenv
from pathlib import Path
import os
import threading
import re
import json
import time
import logging
from collections import defaultdict, deque
from logging.handlers import RotatingFileHandler

BASE_DIR = Path(__file__).resolve().parents[1]
load_dotenv(BASE_DIR / ".env")

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
if not GROQ_API_KEY:
    raise RuntimeError("GROQ_API_KEY manquante (ajoute-la dans le fichier .env)")

import warnings
warnings.filterwarnings("ignore", message=".*Chroma.*deprecated.*")

# Modèles préférés, dans l'ordre. Le premier disponible sur ton compte Groq est choisi
# automatiquement (llama-3.1-8b-instant a été retiré par Groq en 2026).
# Le grand modèle (120b) respecte mieux les documents et écrit une meilleure derja ;
# le petit sert aux tâches rapides (questions de suivi).
TEXT_MODELS = [os.getenv("GROQ_MODEL"), "openai/gpt-oss-120b", "openai/gpt-oss-20b",
               "qwen/qwen3-32b", "llama-3.3-70b-versatile"]
FAST_MODELS = [os.getenv("GROQ_FAST_MODEL"), "openai/gpt-oss-20b", "openai/gpt-oss-120b",
               "qwen/qwen3-32b", "llama-3.3-70b-versatile"]
VISION_MODELS = [os.getenv("GROQ_VISION_MODEL"), "qwen/qwen3.8-27b", "qwen/qwen3.6-27b",
                 "meta-llama/llama-4-scout-17b-16e-instruct", "meta-llama/llama-4-maverick-17b-128e-instruct"]
# Si aucun modèle vision connu n'est là, on prend un modèle du compte dont le nom l'indique.
VISION_HINTS = ("vision", "-vl", "llama-4", "qwen3.", "gemma-3")   # « qwen3.x » = modèles Qwen multimodaux
_AVAILABLE = None


def available_models():
    global _AVAILABLE
    if _AVAILABLE is None:
        from groq import Groq
        _AVAILABLE = {m.id for m in Groq(api_key=GROQ_API_KEY).models.list().data}
    return _AVAILABLE


def pick_model(prefs, kind):
    prefs = [p for p in prefs if p]
    if os.getenv("INFOGUIDE_SKIP_MODEL_CHECK") == "1":
        return prefs[0], True
    try:
        available = available_models()
    except Exception as e:
        print(f"⚠️ Impossible de lister les modèles Groq ({e}) — j'utilise {prefs[0]}")
        return prefs[0], True
    for p in prefs:
        if p in available:
            return p, True
    if kind == "vision":
        guess = sorted(m for m in available if any(h in m.lower() for h in VISION_HINTS))
        if guess:
            return guess[0], True
    print(f"⚠️ Aucun modèle {kind} connu n'est disponible. Modèles du compte : {sorted(available)}")
    return prefs[0], False


MODEL_NAME, _ = pick_model(TEXT_MODELS, "texte")
FAST_MODEL, _ = pick_model(FAST_MODELS, "texte")
VISION_MODEL, VISION_OK = pick_model(VISION_MODELS, "vision")
RATE_LIMIT = int(os.getenv("RATE_LIMIT", "20"))          # requêtes IA / minute / IP
DAILY_LIMIT = int(os.getenv("DAILY_LIMIT", "0"))          # quota global / jour (0 = illimité) — protège ta clé Groq en démo
UPLOAD_ADMIN_ONLY = os.getenv("UPLOAD_ADMIN_ONLY", "0") == "1"
FOLLOWUPS = os.getenv("FOLLOWUPS", "1") == "1"            # questions de suivi automatiques

# ---------------- Logs ----------------
LOG_DIR = Path(os.getenv("INFOGUIDE_LOG_DIR", BASE_DIR / "logs"))
LOG_DIR.mkdir(parents=True, exist_ok=True)
log = logging.getLogger("infoguide")
log.setLevel(logging.INFO)
_fh = RotatingFileHandler(LOG_DIR / "app.log", maxBytes=2_000_000, backupCount=3, encoding="utf-8")
_fh.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(message)s"))
log.addHandler(_fh)
log.addHandler(logging.StreamHandler())
log.info(f"✅ GROQ_API_KEY chargée ({GROQ_API_KEY[:4]}…{GROQ_API_KEY[-2:]}) — modèle {MODEL_NAME} · rapide {FAST_MODEL} · vision {VISION_MODEL}")

# ---------------- FastAPI ----------------
from fastapi import FastAPI, HTTPException, Request, Header, Depends
from fastapi.responses import FileResponse, StreamingResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Optional, Dict

from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from pypdf import PdfReader

try:
    from . import db
    from .rag import RAG, PDF_FOLDER, UPLOAD_FOLDER
    from .eval_rag import run_eval
except ImportError:  # lancé depuis le dossier back/
    import db
    from rag import RAG, PDF_FOLDER, UPLOAD_FOLDER
    from eval_rag import run_eval

FRONT_FOLDER = BASE_DIR / "front"

app = FastAPI(title="InfoGuide API", version="3.0",
              description="Chatbot d'orientation en ingénierie informatique (RAG hybride + Groq)")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
app.mount("/static", StaticFiles(directory=FRONT_FOLDER / "static"), name="static")

db.init()
rag = RAG()
class Fallback:
    """Essaie le grand modèle ; s'il échoue avant le premier mot (quota Groq dépassé, erreur…), on bascule
    tout de suite sur le petit au lieu d'attendre les nouvelles tentatives automatiques (jusqu'à 30 s)."""

    def __init__(self, primary, backup):
        self.primary, self.backup = primary, backup

    def invoke(self, messages):
        try:
            return self.primary.invoke(messages)
        except Exception as e:
            log.warning(f"Grand modèle indisponible ({str(e)[:80]}) — bascule sur {FAST_MODEL}")
            return self.backup.invoke(messages)

    def stream(self, messages):
        started = False
        try:
            for chunk in self.primary.stream(messages):
                started = True
                yield chunk
        except Exception as e:
            if started:
                raise
            log.warning(f"Grand modèle indisponible ({str(e)[:80]}) — bascule sur {FAST_MODEL}")
            yield from self.backup.stream(messages)


llm_fast = ChatGroq(groq_api_key=GROQ_API_KEY, model_name=FAST_MODEL, temperature=0.2)
llm = (Fallback(ChatGroq(groq_api_key=GROQ_API_KEY, model_name=MODEL_NAME, temperature=0.2, max_retries=0), llm_fast)
       if MODEL_NAME != FAST_MODEL else llm_fast)
llm_vision = ChatGroq(groq_api_key=GROQ_API_KEY, model_name=VISION_MODEL, temperature=0.2)

# =====================================================
# 🛡️ Rate limiting + utilisateur courant
# =====================================================
_hits: Dict[str, deque] = defaultdict(deque)


def client_ip(request: Request) -> str:
    """IP réelle du visiteur, même derrière nginx / Streamlit (en-tête X-Forwarded-For)."""
    direct = request.client.host if request.client else "?"
    fwd = request.headers.get("x-forwarded-for")
    if fwd and direct in ("127.0.0.1", "::1", "localhost", "testclient"):
        return fwd.split(",")[0].strip()
    return direct


def rate_limit(request: Request):
    ip = client_ip(request)
    if DAILY_LIMIT and db.questions_today() >= DAILY_LIMIT:
        raise HTTPException(429, "La démo a atteint son quota du jour 🙏 Reviens demain !")
    q, now = _hits[ip], time.time()
    while q and q[0] < now - 60:
        q.popleft()
    if len(q) >= RATE_LIMIT:
        log.warning(f"Rate limit atteint pour {ip}")
        raise HTTPException(429, "Trop de requêtes, réessaie dans une minute ⏳")
    q.append(now)
    return ip


def current_user(authorization: Optional[str] = Header(None)):
    token = authorization.split(" ", 1)[1] if authorization and authorization.startswith("Bearer ") else None
    return db.user_from_token(token)


def require_user(user=Depends(current_user)):
    if not user:
        raise HTTPException(401, "Connexion requise")
    return user


def require_admin(user=Depends(require_user)):
    if not user["is_admin"]:
        raise HTTPException(403, "Réservé à l'administrateur")
    return user


# =====================================================
# 🧾 Prompts
# =====================================================
LANG_RULES = {
    "fr": "Réponds en français.",
    "en": "Answer in English.",
    "ar": "أجب باللغة العربية الفصحى.",
    "tn": ("Réponds en dialecte tunisien (Derja) écrit en lettres latines (arabizi), comme un Tunisien "
           "l'écrit sur Messenger : phrases courtes et naturelles, chiffres pour certains sons "
           "(3 = ع, 7 = ح, 9 = ق, 5 = خ). Garde les termes techniques en français. "
           "Exemples de bon style : 'Fil 1ère année ta9ra barcha maths w programmation.' / "
           "'Ken t7eb l'IA, a7sen choix houwa spécialité Data Science.' / "
           "'Lezem tkhdem 3la projets personnels bech t9awi CV mte3ek.' "
           "Pas de mots inventés, pas de répétitions."),
    "auto": ("Réponds dans la langue de la question : français, anglais, arabe, "
             "ou derja tunisienne en arabizi si l'utilisateur écrit en derja."),
}

DERJA_WORDS = {"chnowa", "chnoua", "chnouwa", "chnia", "chniya", "9addech", "9adech", "kadech", "najjem", "najem",
               "nnajjem", "nheb", "n7eb", "t7eb", "theb", "win", "mta3", "mte3", "mte3i", "bech", "bich", "elli", "ili",
               "3andi", "3andek", "fil", "barcha", "behi", "kifech", "kifeh", "3lech", "3leh", "na9ra", "nekra",
               "nwalli", "twalli", "m3arraf", "ya3ni", "zeda", "taw", "tawa", "mouch", "famma", "fama", "9bal", "ba3d",
               "chkoun", "w9tech", "wa9tech", "lazem", "lezem", "nemchi", "n9ra", "kima", "3la", "m3a", "7aja"}
EN_WORDS = {"what", "which", "how", "can", "where", "the", "is", "are", "do", "does", "will", "after", "should", "who"}


def detect_lang(text: str) -> str:
    """Langue de la question : ar (alphabet arabe), tn (derja en lettres latines), en, ou fr."""
    if re.search(r"[\u0600-\u06FF]", text):
        return "ar"
    words = re.findall(r"[a-z0-9']+", text.lower())
    if sum(w in DERJA_WORDS for w in words) >= 1 or sum(bool(re.search(r"[a-z][379][a-z]|^[379][a-z]", w)) for w in words) >= 2:
        return "tn"
    if sum(w in EN_WORDS for w in words) >= 2:
        return "en"
    return "fr"


LANG_REMINDER = {"fr": "Réponds en français.", "en": "Answer in English only.",
                 "ar": "أجب باللغة العربية فقط.",
                 "tn": "Réponds en derja tunisienne écrite en lettres latines (pas en français, pas en arabe)."}


DERJA_FR = {"chnowa": "quelles", "chnoua": "quelles", "chnouwa": "quelles", "chnia": "quelle", "9addech": "combien",
            "9adech": "combien", "kadech": "combien", "win": "où", "kifech": "comment", "kifeh": "comment",
            "3lech": "pourquoi", "3leh": "pourquoi", "na9ra": "étudier", "na9raha": "étudier", "n9ra": "étudier",
            "nekra": "étudier", "ta9ra": "étudier", "nwalli": "devenir", "twalli": "devenir", "najjem": "peux",
            "najem": "peux", "nnajjem": "peux", "nheb": "veux", "n7eb": "veux", "t7eb": "veux", "3am": "ans",
            "snin": "ans", "3andi": "j'ai", "m3arraf": "reconnu", "mta3": "de", "mte3": "de", "fil": "en",
            "khedma": "travail", "nekhdem": "travailler", "nkhdem": "travailler", "5edma": "travail",
            "lezem": "faut", "lazem": "faut", "flouss": "argent", "kharej": "étranger", "lkharej": "étranger"}


def glossary_fr(text: str) -> str:
    """Traduction mot à mot des mots de derja les plus courants (sans appel au modèle)."""
    return " ".join(DERJA_FR.get(w.lower().strip("?,.!"), w) for w in text.split())


def search_query(question: str, lang: str) -> str:
    """Les documents sont en français : une question en derja, en arabe ou en anglais est traduite
    pour la recherche (la réponse, elle, reste dans la langue de l'utilisateur)."""
    if lang == "fr":
        return question
    fallback = glossary_fr(question) if lang == "tn" else question
    try:
        out = clean(llm_fast.invoke(
            "Traduis cette question en français. Réponds UNIQUEMENT par la question traduite, sur une ligne, "
            "sans titre ni guillemets. Les mots de derja tunisienne : chnowa = quelles, 9addech = combien, "
            "na9ra = étudier, nwalli = devenir, najjem = je peux, win = où.\n\nQuestion : " + question).content)
        m = re.search(r"[«\"]\s*(.+?)\s*[»\"]", out)                 # « … » ou "…" : on garde l'intérieur
        out = m.group(1) if m else [x for x in out.splitlines() if x.strip()][-1]
        out = re.sub(r"^\W*(traduction|question)[^:]*:\s*", "", out.strip(), flags=re.I).strip(" *\u202f")
        if 3 < len(out) < 300:
            return out
    except Exception as e:
        log.warning(f"Traduction de la question impossible ({str(e)[:80]})")
    return fallback


SYSTEM_PROMPT = """Tu es **InfoGuide**, un conseiller d'orientation chaleureux et précis, spécialisé
dans les études d'ingénierie informatique en Tunisie (matières, universités, débouchés, conseils).

Règles :
- Réponds UNIQUEMENT à partir du CONTEXTE fourni (extraits de documents officiels).
- N'ajoute aucune matière, spécialité, établissement, adresse, point fort ou chiffre absent du contexte,
  même s'il te semble probable.
- Si le contexte ne répond pas (ou seulement en partie), dis clairement « les documents ne le précisent pas »
  pour la partie manquante. Tu peux ensuite ajouter un conseil général, dans une section séparée
  intitulée « 💡 Conseil général » pour qu'on ne le confonde pas avec les documents.
- Ne cite jamais les noms de fichiers ni les numéros de page du contexte : réponds directement.
- Structure en Markdown : titres courts, listes, **gras** sur les points clés, tableaux si utile.
- S'il y a plusieurs questions, réponds à chacune dans l'ordre.
- Ne devine jamais (pas de « il est probable que ») : si l'information manque, dis-le simplement.
- N'explique jamais un sigle (ESSAI, ENSI, RNU, IPEI…) : écris-le tel quel, sauf si son nom complet
  figure mot pour mot dans les extraits.
- Ne calcule jamais un score d'orientation ou de concours avec une moyenne ou un bulletin : la FG n'est pas
  la moyenne. Explique la formule et dis qu'il faut les notes du bac ; ne compare pas à des seuils absents du contexte.
- Pas de LaTeX : écris les formules en texte simple, par exemple `FG + (M + Info) / 2`.
- Dans un tableau, pas de puces ni de retours à la ligne dans les cases : fais une liste sous le tableau si besoin.
- Ne conclus jamais qu'une chose n'existe pas (« aucune autre école ») : les extraits fournis ne
  sont qu'une partie des documents. Dis plutôt « les extraits consultés ne le précisent pas ».
- N'utilise jamais de balises HTML (pas de <br>) : dans un tableau, sépare les éléments par « ; ».
- Sois concis et concret.
- {lang_rule}
{extra}"""

COMPARE_RULE = """
MODE COMPARATEUR : l'utilisateur veut comparer des établissements.
Produis d'abord un **tableau comparatif Markdown** (lignes = critères : Type (public/privé), Adresse,
Spécialités, Points forts, Profil idéal ; colonnes = établissements). Chaque case ne contient que ce
que disent les documents ; écris « non précisé » sinon (ne déduis pas de points forts). Puis une courte section « 🎯 Mon conseil » selon les profils."""

VISION_RULE = """
Une IMAGE est jointe (relevé de notes, emploi du temps, capture…). Décris brièvement ce que tu y vois,
puis réponds à la question en t'appuyant sur l'image ET le contexte. Un bulletin de l'année n'est pas un
relevé du bac : ne calcule pas de FG ni de score avec, donne plutôt les points forts et les pistes."""


# =====================================================
# 📦 Modèles
# =====================================================
class ChatTurn(BaseModel):
    role: str
    content: str


class Question(BaseModel):
    question: str = Field(..., min_length=1, max_length=4000)
    history: List[ChatTurn] = []
    lang: str = "auto"
    mode: str = "chat"                 # chat | compare
    items: List[str] = []              # établissements à comparer
    image: Optional[str] = None        # data URL base64 (jpeg/png)
    k: int = Field(6, ge=1, le=10)
    followups: bool = True             # générer les questions de suivi


class QuizIn(BaseModel):
    answers: Dict[str, str]
    lang: str = "fr"


class Feedback(BaseModel):
    question: str
    answer: str
    rating: int
    comment: Optional[str] = None


class Register(BaseModel):
    email: str = Field(..., min_length=5, max_length=120)
    name: str = Field(..., min_length=2, max_length=60)
    password: str = Field(..., min_length=6, max_length=128)


class Login(BaseModel):
    email: str
    password: str


class ShareIn(BaseModel):
    title: str
    msgs: list


# =====================================================
# 🔧 Outils RAG
# =====================================================
MAX_CHUNKS = int(os.getenv("MAX_CHUNKS", "16"))   # plafond d'extraits quand le message pose plusieurs questions


def split_questions(text: str) -> List[str]:
    """« A ? · B ? » → ["A ?", "B ?"] : chaque question est cherchée séparément."""
    parts = [p.strip(" ·;-•\n") for p in re.split(r"(?<=\?)|\s·\s|\n+", text)]
    return [p for p in parts if len(p.split()) >= 3]


ACRONYM_RE = re.compile(r"\b[A-Z][A-Z'’\-]{2,}[a-zA-Z]*\b")


def acronym_chunks(text: str, limit: int = 2):
    """Extraits qui citent un sigle de la question (ESSAI, SUP'COM…) : la recherche sémantique les rate souvent.
    Parmi eux, on garde ceux qui partagent le plus de mots avec la question (ex : « concours »)."""
    words = {w for w in re.findall(r"[a-zà-ÿ]{5,}", text.lower())}
    out = []
    for acr in set(ACRONYM_RE.findall(text)):
        if acr in ("MP", "PC", "PDF", "LMD"):
            continue
        hits = [d for d in getattr(rag, "docs", []) if re.search(r"\b" + re.escape(acr) + r"\b", d.page_content)]
        hits.sort(key=lambda d: -(sum(w in d.page_content.lower() for w in words) * 2 + d.page_content.count(acr)))
        out += hits[:limit]
    return out


def allowed_uploads(user) -> set:
    """PDF ajoutés que cet utilisateur a le droit d'utiliser : les siens seulement (un invité : ceux des invités)."""
    return {u["name"] for u in db.list_uploads(user["id"] if user else None)}


def retrieve_docs(q: Question, user=None, uploads: Optional[set] = None):
    """Extraits à donner au modèle, dans l'ordre : même logique pour le chat et pour l'évaluation.
    Les PDF ajoutés par un autre utilisateur ne sont jamais utilisés (uploads = ceux qu'on autorise)."""
    lang = q.lang if q.lang in LANG_REMINDER else detect_lang(q.question)
    q_search = search_query(q.question, lang)
    query = q_search
    # question courte de suivi ("et à l'étranger ?") → on l'enrichit avec la question précédente
    prev = [t.content for t in q.history if t.role == "user"]
    if prev and len(query.split()) < 6:
        query = prev[-1] + " " + query
    if q.mode == "compare" and q.items:
        docs, seen = [], set()
        for it in q.items:
            for d in rag.search(f"{it} spécialités adresse", k=3):
                key = (d.metadata.get("source"), d.page_content[:80])
                if key not in seen:
                    seen.add(key)
                    docs.append(d)
    elif len(parts := split_questions(q_search)) > 1:
        # Plusieurs questions dans un même message : on cherche pour chacune puis on fusionne,
        # sinon les k extraits ne couvrent que la première ou la plus « bruyante ».
        found = [rag.search(p, k=max(2, min(q.k, 4))) for p in parts[:6]]
        docs, seen = [], set()
        for rank in range(max(len(f) for f in found)):
            for f in found:
                if rank < len(f):
                    d = f[rank]
                    key = (d.metadata.get("source"), d.page_content[:80])
                    if key not in seen and len(docs) < MAX_CHUNKS:
                        seen.add(key)
                        docs.append(d)
    else:
        docs = rag.search(query, k=q.k + 2)
        if q_search != q.question:                       # on cherche aussi avec la question d'origine
            seen = {(d.metadata.get("source"), d.page_content[:80]) for d in docs}
            docs += [d for d in rag.search(q.question, k=2) if (d.metadata.get("source"), d.page_content[:80]) not in seen]
    extra = [d for d in acronym_chunks(q_search + " " + q.question)
             if (d.metadata.get("source"), d.page_content[:80]) not in {(x.metadata.get("source"), x.page_content[:80]) for x in docs}]
    docs = extra + docs
    allowed = allowed_uploads(user) if uploads is None else uploads
    docs = [d for d in docs if not (UPLOAD_FOLDER / str(d.metadata.get("source"))).exists()
            or d.metadata.get("source") in allowed]
    log.info(f"[{lang}] recherche : {q_search[:90]!r} → {[d.metadata.get('source') for d in docs]}")
    return docs, lang


def retrieve(q: Question, user=None):
    docs, lang = retrieve_docs(q, user)

    context = "\n\n---\n\n".join(
        f"[{d.metadata.get('source', '?')} p.{d.metadata.get('page', '?')}]\n{d.page_content}" for d in docs)
    sources, seen = [], set()
    for d in docs:
        key = (d.metadata.get("source"), d.metadata.get("page"))
        if key not in seen:
            seen.add(key)
            txt = d.page_content.replace("\n", " ")
            sources.append({"source": key[0], "page": key[1], "extrait": txt[:240] + ("…" if len(txt) > 240 else ""),
                            "user_doc": (UPLOAD_FOLDER / str(key[0])).exists()})   # PDF ajouté par un utilisateur
    return context, sources, lang


def build_messages(q: Question, context: str, lang: str = "fr"):
    extra = (COMPARE_RULE if q.mode == "compare" else "") + (VISION_RULE if q.image else "")
    msgs = [SystemMessage(content=SYSTEM_PROMPT.format(lang_rule=LANG_RULES.get(lang, LANG_RULES["auto"]),
                                                       extra=extra))]
    for turn in q.history[-8:]:
        msgs.append(HumanMessage(content=turn.content) if turn.role == "user" else AIMessage(content=turn.content))
    text = f"CONTEXTE :\n{context}\n\nQUESTION :\n{q.question}\n\n({LANG_REMINDER.get(lang, LANG_REMINDER['fr'])})"
    if q.image:
        msgs.append(HumanMessage(content=[{"type": "text", "text": text},
                                          {"type": "image_url", "image_url": {"url": q.image}}]))
    else:
        msgs.append(HumanMessage(content=text))
    return msgs


THINK_RE = re.compile(r"<think>.*?</think>", re.S)


BR_RE = re.compile(r"\s*<br\s*/?>\s*", re.I)
PARTIAL_TAG_RE = re.compile(r"<[a-zA-Z/]{0,3}\s*/?$")


def visible_text(raw: str, final: bool = False) -> str:
    """Texte affichable : sans raisonnement <think>, sans balises <br>."""
    text = THINK_RE.sub("", raw or "")
    if "<think>" in text:
        text = text[:text.index("<think>")]
    text = BR_RE.sub(" ; ", text)
    if not final:                                   # une balise peut arriver en plusieurs morceaux
        m = PARTIAL_TAG_RE.search(text)
        if m:
            text = text[:m.start()]
    return text.lstrip()


def clean(text: str) -> str:
    """Retire un éventuel raisonnement <think>…</think> (modèles Qwen) et les <br>."""
    return visible_text(text, final=True).strip()


def extract_json(text: str, opener="{", closer="}"):
    text = clean(text)
    try:
        return json.loads(text[text.index(opener): text.rindex(closer) + 1])
    except Exception:
        return None


def followups(question: str, answer: str, lang: str):
    prompt = (f"Question de l'étudiant : {question}\nRéponse donnée : {answer[:1500]}\n\n"
              "Propose exactement 3 questions de suivi courtes (max 10 mots chacune) que l'étudiant "
              "pourrait poser ensuite, dans la MÊME langue que la réponse. "
              "Réponds UNIQUEMENT par un tableau JSON de 3 chaînes, sans texte autour.")
    try:
        items = extract_json(llm_fast.invoke(prompt).content, "[", "]")
        return [str(x)[:120] for x in items][:3] if isinstance(items, list) else []
    except Exception:
        return []


# =====================================================
# 🌐 Pages & fichiers
# =====================================================
@app.get("/", include_in_schema=False)
def home():
    return FileResponse(FRONT_FOLDER / "index.html")


@app.get("/s/{sid}", include_in_schema=False)
def shared_page(sid: str):
    return FileResponse(FRONT_FOLDER / "index.html")


@app.get("/assets/{name}", include_in_schema=False)
def assets(name: str):
    folder = (FRONT_FOLDER / "assets").resolve()
    path = (folder / name).resolve()
    if path.parent != folder or not path.exists():
        raise HTTPException(404)
    return FileResponse(path)


@app.get("/health")
def health():
    return {"status": "ok", "model": MODEL_NAME, "vision_model": VISION_MODEL, "chunks": rag.count(),
            "upload_admin_only": UPLOAD_ADMIN_ONLY}


# =====================================================
# 🔐 Authentification
# =====================================================
@app.post("/auth/register")
def register(r: Register):
    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", r.email):
        raise HTTPException(400, "Email invalide")
    try:
        uid = db.create_user(r.email, r.name, r.password)
    except Exception:
        raise HTTPException(409, "Cet email est déjà utilisé") from None
    log.info(f"Nouvel utilisateur : {r.email}")
    user = db.user_from_token(tok := db.new_session(uid))
    return {"token": tok, "user": user}


@app.post("/auth/login")
def login(creds: Login):
    u = db.check_user(creds.email, creds.password)
    if not u:
        raise HTTPException(401, "Email ou mot de passe incorrect")
    tok = db.new_session(u["id"])
    return {"token": tok, "user": db.user_from_token(tok)}


@app.post("/auth/logout")
def logout(authorization: Optional[str] = Header(None)):
    if authorization and authorization.startswith("Bearer "):
        db.delete_session(authorization.split(" ", 1)[1])
    return {"ok": True}


@app.get("/auth/me")
def me(user=Depends(require_user)):
    return user


# =====================================================
# 💬 Conversations (sauvegardées en base pour les utilisateurs connectés)
# =====================================================
@app.get("/conversations")
def conversations(user=Depends(require_user)):
    return {"conversations": db.list_conversations(user["id"])}


@app.put("/conversations/{cid}")
def save_conversation(cid: str, conv: dict, user=Depends(require_user)):
    conv["id"] = cid
    db.save_conversation(user["id"], conv)
    return {"ok": True}


@app.delete("/conversations/{cid}")
def delete_conversation(cid: str, user=Depends(require_user)):
    db.delete_conversation(user["id"], cid)
    return {"ok": True}


# =====================================================
# 🤖 Questions / réponses
# =====================================================
@app.post("/ask")
def ask(q: Question, request: Request, user=Depends(current_user)):
    """Réponse complète (compatible avec l'ancien frontend Streamlit)."""
    ip = rate_limit(request)
    context, sources, lang = retrieve(q, user)
    t0 = time.time()
    try:
        model = llm_vision if q.image else llm
        answer = clean(model.invoke(build_messages(q, context, lang)).content)
        ok = True
    except Exception as e:
        log.error(f"Erreur Groq : {e}")
        raise HTTPException(502, f"Erreur Groq : {e}") from e
    dt = round(time.time() - t0, 2)
    db.log_question(user_id=user and user["id"], ip=ip, question=q.question, lang=q.lang, mode=q.mode,
                    latency=dt, sources=[s["source"] for s in sources], ok=ok)
    return {"answer": answer, "sources": sources, "duration": dt}


@app.post("/ask/stream")
def ask_stream(q: Question, request: Request, user=Depends(current_user)):
    """Streaming NDJSON : sources → tokens → questions de suivi → done."""
    ip = rate_limit(request)
    context, sources, lang = retrieve(q, user)
    model = llm_vision if q.image else llm

    def gen():
        t0, answer, ok = time.time(), "", True
        yield json.dumps({"type": "sources", "sources": sources}) + "\n"
        raw = ""
        try:
            if q.image and not VISION_OK:
                raise RuntimeError("aucun modèle vision n'est disponible sur ton compte Groq")
            for chunk in model.stream(build_messages(q, context, lang)):
                if not chunk.content:
                    continue
                raw += chunk.content
                visible = visible_text(raw)
                if visible.startswith(answer) and len(visible) > len(answer):
                    yield json.dumps({"type": "token", "content": visible[len(answer):]}) + "\n"
                    answer = visible
            visible = visible_text(raw, final=True)
            if visible.startswith(answer) and len(visible) > len(answer):
                yield json.dumps({"type": "token", "content": visible[len(answer):]}) + "\n"
                answer = visible
        except Exception as e:
            ok = False
            log.error(f"Erreur Groq (stream) : {e}")
            yield json.dumps({"type": "error", "content": f"Erreur du modèle : {e}"}) + "\n"
        dt = round(time.time() - t0, 2)
        yield json.dumps({"type": "meta", "duration": dt, "model": VISION_MODEL if q.image else MODEL_NAME}) + "\n"
        if ok and FOLLOWUPS and q.followups and answer:
            items = followups(q.question, answer, q.lang)
            if items:
                yield json.dumps({"type": "followups", "items": items}) + "\n"
        db.log_question(user_id=user and user["id"], ip=ip, question=q.question, lang=q.lang,
                        mode="vision" if q.image else q.mode, latency=dt,
                        sources=[s["source"] for s in sources], ok=ok)
        yield json.dumps({"type": "done"}) + "\n"

    return StreamingResponse(gen(), media_type="application/x-ndjson")


@app.post("/transcribe")
async def transcribe(request: Request, filename: str = "audio.wav", lang: Optional[str] = None):
    """Dictée vocale : audio brut → texte (Whisper sur Groq)."""
    rate_limit(request)
    data = await request.body()
    if not data or len(data) > 20 * 1024 * 1024:
        raise HTTPException(400, "Audio vide ou trop volumineux")
    try:
        from groq import Groq
        r = Groq(api_key=GROQ_API_KEY).audio.transcriptions.create(
            file=(Path(filename).name, data), model=os.getenv("GROQ_STT_MODEL", "whisper-large-v3-turbo"),
            language=lang if lang in ("fr", "en", "ar") else None,
            # Vocabulaire du domaine : aide Whisper à bien écrire les noms d'écoles et la derja
            prompt="Orientation en informatique en Tunisie : matières, spécialités, ESPRIT, INSAT, ENSI, "
                   "Tek-Up, Manouba, El Manar. Chnowa el matières elli bech na9raha ? Nheb na3ref.")
        return {"text": r.text.strip()}
    except Exception as e:
        log.error(f"Erreur transcription : {e}")
        raise HTTPException(502, f"Transcription impossible : {e}") from e


# =====================================================
# 🧭 Quiz d'orientation
# =====================================================
QUIZ_PROMPT = """Tu es conseiller d'orientation en informatique en Tunisie.
Voici les réponses d'un étudiant à un quiz d'orientation :
{answers}

Contexte (documents officiels) :
{context}

Analyse son profil et réponds UNIQUEMENT avec un objet JSON valide (aucun texte autour) :
{{
 "profil": "titre accrocheur du profil (ex: 'Le Bâtisseur de données')",
 "resume": "2 phrases qui décrivent l'étudiant",
 "specialites": [{{"nom": "...", "score": 0-100, "pourquoi": "1 phrase"}}, ... 3 éléments, triés par score],
 "universites": [{{"nom": "établissement du contexte", "pourquoi": "1 phrase basée sur ses spécialités dans le contexte"}}, ... 3 éléments],
 "metiers": ["...", "...", "...", "..."],
 "competences": ["compétence à développer", ... 4 éléments],
 "conseils": ["conseil concret", ... 3 éléments]
}}
{lang_rule}"""


@app.post("/quiz")
def quiz(qz: QuizIn, request: Request, user=Depends(current_user)):
    ip = rate_limit(request)
    answers = "\n".join(f"- {k} → {v}" for k, v in qz.answers.items())
    docs = rag.search("universités spécialités débouchés métiers " + " ".join(qz.answers.values()), k=6)
    context = "\n\n".join(d.page_content for d in docs)
    t0 = time.time()
    try:
        out = llm.invoke(QUIZ_PROMPT.format(answers=answers, context=context,
                                                 lang_rule="Rédige les valeurs en " + {"en": "anglais", "ar": "arabe", "tn": "derja tunisienne en lettres latines, phrases courtes et naturelles (ex : 'T7eb l'IA w l'data, "
                                                       "donc Data Science twalli m3ak.'), termes techniques en français"}.get(qz.lang, "français") + ".")).content
    except Exception as e:
        raise HTTPException(502, f"Erreur Groq : {e}") from e
    data = extract_json(out) or {"profil": "Ton profil", "resume": out, "specialites": [], "universites": [],
                                 "metiers": [], "competences": [], "conseils": []}
    db.log_question(user_id=user and user["id"], ip=ip, question="[quiz] " + answers[:300], lang=qz.lang,
                    mode="quiz", latency=round(time.time() - t0, 2), sources=[], ok=True)
    return data


@app.get("/universities")
def universities():
    return {"universities": rag.universities()}


@app.get("/universities/details")
def universities_details():
    """Fiches détaillées (type, adresse, téléphone, spécialités) extraites des PDF."""
    return {"universities": rag.university_details()}


# =====================================================
# 📚 Documents
# =====================================================
def _pdf_info(path: Path):
    try:
        pages = len(PdfReader(path).pages)
    except Exception:
        pages = None
    return pages, round(path.stat().st_size / 1024, 1)


def _find_pdf(name: str):
    """Chemin d'un PDF (base officielle ou ajouts), protégé contre le path traversal."""
    for folder in (PDF_FOLDER, UPLOAD_FOLDER):
        path = (folder / name).resolve()
        if path.parent == folder.resolve() and path.exists():
            return path
    return None


@app.get("/documents")
def documents(mine: bool = False, user=Depends(current_user)):
    """mine=true : uniquement les PDF ajoutés par l'utilisateur courant (invité = ajouts sans compte)."""
    if mine:
        out = []
        for u in db.list_uploads(user["id"] if user else None):
            path = UPLOAD_FOLDER / u["name"]
            if path.exists():
                out.append({"name": u["name"], "pages": u["pages"], "chunks": rag.chunks_of(u["name"]),
                            "size_kb": u["size_kb"], "added": u["ts"], "mine": True})
        return {"documents": out}
    docs = []
    for pdf in sorted(PDF_FOLDER.glob("*.pdf")):              # base officielle
        pages, size = _pdf_info(pdf)
        docs.append({"name": pdf.name, "pages": pages, "chunks": rag.chunks_of(pdf.name), "size_kb": size, "mine": False})
    return {"documents": docs}


@app.get("/documents/{name}", include_in_schema=False)
def get_document(name: str, t: Optional[str] = None, authorization: Optional[str] = Header(None)):
    """PDF de la base : publics. PDF ajoutés : seulement pour leur propriétaire ou l'admin
    (le lien s'ouvre dans un nouvel onglet, d'où le jeton accepté dans l'URL : ?t=…)."""
    path = _find_pdf(name)
    if not path:
        raise HTTPException(404, "Document introuvable")
    up = db.get_upload(name)
    if up and up["user_id"] is not None:
        user = current_user(authorization) or db.user_from_token(t)
        if not user or (user["id"] != up["user_id"] and not user["is_admin"]):
            raise HTTPException(404, "Document introuvable")
    return FileResponse(path, media_type="application/pdf")


@app.delete("/documents/{name}")
def delete_document(name: str, user=Depends(current_user)):
    """Supprime un PDF ajouté par l'utilisateur (les documents de la base officielle ne sont pas supprimables)."""
    up = db.get_upload(name)
    if not up:
        raise HTTPException(404, "Ce document ne fait pas partie de tes ajouts")
    owner_ok = (user and up["user_id"] == user["id"]) or (user is None and up["user_id"] is None and not UPLOAD_ADMIN_ONLY)
    if not (owner_ok or (user and user["is_admin"])):
        raise HTTPException(403, "Tu ne peux supprimer que tes propres documents")
    n = rag.remove_pdf(name)
    (UPLOAD_FOLDER / name).unlink(missing_ok=True)
    db.delete_upload(name)
    log.info(f"PDF supprimé : {name} ({n} chunks)")
    return {"ok": True, "name": name, "chunks_removed": n}


@app.post("/upload")
async def upload(request: Request, filename: str, user=Depends(current_user)):
    """Ajoute un PDF de l'utilisateur à la base de connaissances (corps = binaire brut du PDF)."""
    if UPLOAD_ADMIN_ONLY and not (user and user["is_admin"]):
        raise HTTPException(403, "Seul l'administrateur peut ajouter des documents sur la démo")
    rate_limit(request)
    name = Path(filename).name
    if not name.lower().endswith(".pdf"):
        raise HTTPException(400, "Seuls les fichiers PDF sont acceptés")
    if (PDF_FOLDER / name).exists():
        raise HTTPException(409, "Un document de la base porte déjà ce nom : renomme ton fichier")
    existing = db.get_upload(name)
    if existing and existing["user_id"] != (user["id"] if user else None):
        raise HTTPException(409, "Un autre utilisateur a déjà ajouté un document avec ce nom : renomme ton fichier")
    data = await request.body()
    if not data.startswith(b"%PDF"):
        raise HTTPException(400, "Fichier PDF invalide")
    if len(data) > 20 * 1024 * 1024:
        raise HTTPException(413, "PDF trop volumineux (max 20 Mo)")
    path = UPLOAD_FOLDER / name
    path.write_bytes(data)
    try:
        n = rag.add_pdf(path)
    except Exception as e:
        path.unlink(missing_ok=True)
        raise HTTPException(400, f"Lecture impossible : {e}") from e
    pages, size = _pdf_info(path)
    db.add_upload(name, user["id"] if user else None, pages, n, size)
    log.info(f"PDF ajouté : {name} ({n} chunks)")
    return {"ok": True, "name": name, "chunks": n}


# =====================================================
# 👍 Feedback, partage, stats
# =====================================================
@app.post("/feedback")
def feedback(f: Feedback, user=Depends(current_user)):
    db.add_feedback(user and user["id"], f.question, f.answer, f.rating, f.comment)
    return {"ok": True}


@app.post("/share")
def share(s: ShareIn):
    sid = db.create_share(s.title[:120], {"msgs": s.msgs[:200]})
    return {"id": sid, "url": f"/s/{sid}"}


@app.get("/api/share/{sid}")
def get_share(sid: str):
    data = db.get_share(sid)
    if not data:
        raise HTTPException(404, "Lien de partage introuvable")
    return data


@app.get("/stats")
def stats():
    s = db.admin_stats()
    return {"documents": len(list(PDF_FOLDER.glob("*.pdf"))), "uploads": len(db.list_uploads(all_users=True)), "chunks": rag.count(),
            "likes": s["likes"], "dislikes": s["dislikes"], "questions": s["questions"], "model": MODEL_NAME}


# =====================================================
# 🛠️ Admin : dashboard + évaluation du RAG
# =====================================================
@app.get("/admin/stats")
def admin_stats(user=Depends(require_admin)):
    s = db.admin_stats()
    s["documents"] = len(list(PDF_FOLDER.glob("*.pdf")))
    s["chunks"] = rag.count()
    s["eval"] = db.last_eval()
    return s


EVAL_STATE = {"running": False, "done": 0, "total": 0, "error": None, "started": None}


def _run_full_eval():
    def progress(i, n):
        EVAL_STATE.update(done=i, total=n)
    k = Question.model_fields["k"].default
    results = run_eval(rag, llm, llm_fast, SYSTEM_PROMPT.format(lang_rule=LANG_RULES["fr"], extra=""), k=k,
                       get_docs=lambda question: retrieve_docs(Question(question=question, k=k), uploads=set())[0][:k],
                       pause=float(os.getenv("EVAL_PAUSE", "3")), on_progress=progress)
    db.save_eval(results)
    log.info(f"Évaluation RAG : {results['summary']}")
    return results


def _eval_thread():
    try:
        _run_full_eval()
        EVAL_STATE.update(done=EVAL_STATE["total"])
    except Exception as e:
        log.error(f"Évaluation échouée : {e}")
        EVAL_STATE["error"] = str(e)[:300]
    finally:
        EVAL_STATE["running"] = False


@app.post("/admin/eval")
def admin_eval(background: bool = False, user=Depends(require_admin)):
    """Évaluation complète (réponses + juge). Avec le quota gratuit de Groq, 29 questions prennent
    plusieurs minutes : background=true la lance en arrière-plan (suivi : GET /admin/eval/status)."""
    if not background:
        return _run_full_eval()
    if EVAL_STATE["running"]:
        return EVAL_STATE
    EVAL_STATE.update(running=True, done=0, total=0, error=None, started=time.time())
    threading.Thread(target=_eval_thread, daemon=True).start()
    return EVAL_STATE


@app.get("/admin/eval/status")
def admin_eval_status(user=Depends(require_admin)):
    return EVAL_STATE


@app.exception_handler(Exception)
async def unhandled(request: Request, exc: Exception):
    log.exception(f"Erreur non gérée sur {request.url.path}")
    return JSONResponse(status_code=500, content={"detail": "Erreur interne du serveur"})
