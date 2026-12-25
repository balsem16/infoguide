# =====================================================
# 🗄️ InfoGuide — Base de données SQLite (utilisateurs, conversations, logs…)
# =====================================================
import hashlib
import json
import os
import secrets
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path

DATA_DIR = Path(os.getenv("INFOGUIDE_DATA_DIR", Path(__file__).resolve().parents[1] / "data"))
DATA_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = DATA_DIR / "infoguide.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  email TEXT UNIQUE NOT NULL,
  name TEXT NOT NULL,
  pw_hash TEXT NOT NULL,
  salt TEXT NOT NULL,
  is_admin INTEGER DEFAULT 0,
  created REAL
);
CREATE TABLE IF NOT EXISTS sessions(
  token TEXT PRIMARY KEY,
  user_id INTEGER NOT NULL,
  expires REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS conversations(
  id TEXT NOT NULL,
  user_id INTEGER NOT NULL,
  title TEXT,
  data TEXT,
  pinned INTEGER DEFAULT 0,
  updated REAL,
  PRIMARY KEY(id, user_id)
);
CREATE TABLE IF NOT EXISTS logs(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ts REAL, user_id INTEGER, ip TEXT,
  question TEXT, lang TEXT, mode TEXT,
  latency REAL, sources TEXT, ok INTEGER
);
CREATE TABLE IF NOT EXISTS feedback(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ts REAL, user_id INTEGER,
  question TEXT, answer TEXT, rating INTEGER, comment TEXT
);
CREATE TABLE IF NOT EXISTS shares(
  id TEXT PRIMARY KEY, ts REAL, title TEXT, data TEXT
);
CREATE TABLE IF NOT EXISTS uploads(
  name TEXT PRIMARY KEY, user_id INTEGER, ts REAL, pages INTEGER, chunks INTEGER, size_kb REAL
);
CREATE TABLE IF NOT EXISTS eval_runs(
  id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, results TEXT
);
"""


@contextmanager
def db():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init():
    with db() as c:
        c.executescript(SCHEMA)


# ---------------- Mots de passe & sessions ----------------
def _hash(password: str, salt: str) -> str:
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 200_000).hex()


def create_user(email: str, name: str, password: str):
    salt = secrets.token_hex(16)
    with db() as c:
        admin_email = os.getenv("ADMIN_EMAIL", "").strip().lower()
        if admin_email:                       # démo publique : seul cet email est admin
            is_admin = email.lower().strip() == admin_email
        else:                                 # en local : le 1er inscrit devient admin
            is_admin = c.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0
        cur = c.execute(
            "INSERT INTO users(email,name,pw_hash,salt,is_admin,created) VALUES(?,?,?,?,?,?)",
            (email.lower().strip(), name.strip(), _hash(password, salt), salt, int(is_admin), time.time()),
        )
        return cur.lastrowid


def check_user(email: str, password: str):
    with db() as c:
        u = c.execute("SELECT * FROM users WHERE email=?", (email.lower().strip(),)).fetchone()
    if u and secrets.compare_digest(u["pw_hash"], _hash(password, u["salt"])):
        return dict(u)
    return None


def new_session(user_id: int, days: int = 30) -> str:
    token = secrets.token_urlsafe(32)
    with db() as c:
        c.execute("INSERT INTO sessions VALUES(?,?,?)", (token, user_id, time.time() + days * 86400))
    return token


def user_from_token(token: str):
    if not token:
        return None
    with db() as c:
        r = c.execute(
            "SELECT u.id,u.email,u.name,u.is_admin FROM sessions s JOIN users u ON u.id=s.user_id "
            "WHERE s.token=? AND s.expires>?", (token, time.time())).fetchone()
    return dict(r) if r else None


def delete_session(token: str):
    with db() as c:
        c.execute("DELETE FROM sessions WHERE token=?", (token,))


# ---------------- Conversations ----------------
def list_conversations(user_id: int):
    with db() as c:
        rows = c.execute("SELECT data FROM conversations WHERE user_id=? ORDER BY updated DESC", (user_id,)).fetchall()
    return [json.loads(r["data"]) for r in rows]


def save_conversation(user_id: int, conv: dict):
    with db() as c:
        c.execute(
            "INSERT OR REPLACE INTO conversations(id,user_id,title,data,pinned,updated) VALUES(?,?,?,?,?,?)",
            (conv["id"], user_id, conv.get("title", ""), json.dumps(conv, ensure_ascii=False),
             int(bool(conv.get("pinned"))), conv.get("updated", time.time() * 1000)),
        )


def delete_conversation(user_id: int, conv_id: str):
    with db() as c:
        c.execute("DELETE FROM conversations WHERE user_id=? AND id=?", (user_id, conv_id))


# ---------------- Logs / feedback / partage / éval ----------------
def log_question(**kw):
    with db() as c:
        c.execute(
            "INSERT INTO logs(ts,user_id,ip,question,lang,mode,latency,sources,ok) VALUES(?,?,?,?,?,?,?,?,?)",
            (time.time(), kw.get("user_id"), kw.get("ip"), kw.get("question"), kw.get("lang"),
             kw.get("mode"), kw.get("latency"), json.dumps(kw.get("sources", []), ensure_ascii=False),
             int(kw.get("ok", True))),
        )


def questions_today() -> int:
    start = time.mktime(time.localtime()[:3] + (0, 0, 0, 0, 0, -1))
    with db() as c:
        return c.execute("SELECT COUNT(*) FROM logs WHERE ts>=?", (start,)).fetchone()[0]


def add_feedback(user_id, question, answer, rating, comment=None):
    with db() as c:
        c.execute("INSERT INTO feedback(ts,user_id,question,answer,rating,comment) VALUES(?,?,?,?,?,?)",
                  (time.time(), user_id, question, answer, rating, comment))


def create_share(title: str, data: dict) -> str:
    sid = secrets.token_urlsafe(8)
    with db() as c:
        c.execute("INSERT INTO shares VALUES(?,?,?,?)", (sid, time.time(), title, json.dumps(data, ensure_ascii=False)))
    return sid


def get_share(sid: str):
    with db() as c:
        r = c.execute("SELECT * FROM shares WHERE id=?", (sid,)).fetchone()
    return {"title": r["title"], "ts": r["ts"], **json.loads(r["data"])} if r else None


# ---------------- Documents ajoutés par les utilisateurs ----------------
def add_upload(name, user_id, pages, chunks, size_kb):
    with db() as c:
        c.execute("INSERT OR REPLACE INTO uploads VALUES(?,?,?,?,?,?)",
                  (name, user_id, time.time(), pages, chunks, size_kb))


def get_upload(name):
    with db() as c:
        r = c.execute("SELECT * FROM uploads WHERE name=?", (name,)).fetchone()
    return dict(r) if r else None


def list_uploads(user_id=None, all_users=False):
    with db() as c:
        if all_users:
            rows = c.execute("SELECT * FROM uploads ORDER BY ts DESC").fetchall()
        elif user_id is None:
            rows = c.execute("SELECT * FROM uploads WHERE user_id IS NULL ORDER BY ts DESC").fetchall()
        else:
            rows = c.execute("SELECT * FROM uploads WHERE user_id=? ORDER BY ts DESC", (user_id,)).fetchall()
    return [dict(r) for r in rows]


def delete_upload(name):
    with db() as c:
        c.execute("DELETE FROM uploads WHERE name=?", (name,))


def save_eval(results: dict):
    with db() as c:
        c.execute("INSERT INTO eval_runs(ts,results) VALUES(?,?)", (time.time(), json.dumps(results, ensure_ascii=False)))


def last_eval():
    with db() as c:
        r = c.execute("SELECT * FROM eval_runs ORDER BY id DESC LIMIT 1").fetchone()
    return {"ts": r["ts"], **json.loads(r["results"])} if r else None


# ---------------- Statistiques (dashboard admin) ----------------
def admin_stats():
    now = time.time()
    with db() as c:
        def one(q, *a):
            return c.execute(q, a).fetchone()[0]
        stats = {
            "users": one("SELECT COUNT(*) FROM users"),
            "conversations": one("SELECT COUNT(*) FROM conversations"),
            "questions": one("SELECT COUNT(*) FROM logs"),
            "questions_24h": one("SELECT COUNT(*) FROM logs WHERE ts>?", now - 86400),
            "avg_latency": round(one("SELECT COALESCE(AVG(latency),0) FROM logs WHERE ok=1"), 2),
            "errors": one("SELECT COUNT(*) FROM logs WHERE ok=0"),
            "likes": one("SELECT COUNT(*) FROM feedback WHERE rating=1"),
            "dislikes": one("SELECT COUNT(*) FROM feedback WHERE rating=-1"),
        }
        days = []
        for i in range(13, -1, -1):
            start = time.mktime(time.localtime(now - i * 86400)[:3] + (0, 0, 0, 0, 0, -1))
            n = one("SELECT COUNT(*) FROM logs WHERE ts>=? AND ts<?", start, start + 86400)
            days.append({"day": time.strftime("%d/%m", time.localtime(start)), "n": n})
        stats["per_day"] = days
        stats["langs"] = [dict(r) for r in c.execute(
            "SELECT COALESCE(lang,'auto') lang, COUNT(*) n FROM logs GROUP BY lang ORDER BY n DESC")]
        stats["modes"] = [dict(r) for r in c.execute(
            "SELECT COALESCE(mode,'chat') mode, COUNT(*) n FROM logs GROUP BY mode ORDER BY n DESC")]
        stats["top_questions"] = [dict(r) for r in c.execute(
            "SELECT LOWER(TRIM(question)) q, COUNT(*) n FROM logs WHERE mode='chat' "
            "GROUP BY LOWER(TRIM(question)) ORDER BY n DESC LIMIT 8")]
        src_count = {}
        for (s,) in c.execute("SELECT sources FROM logs WHERE sources IS NOT NULL"):
            for x in json.loads(s or "[]"):
                src_count[x] = src_count.get(x, 0) + 1
        stats["top_sources"] = sorted(({"source": k, "n": v} for k, v in src_count.items()),
                                      key=lambda x: -x["n"])[:8]
        stats["recent_feedback"] = [dict(r) for r in c.execute(
            "SELECT ts, question, rating FROM feedback ORDER BY id DESC LIMIT 6")]
    return stats
