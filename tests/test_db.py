"""Tests unitaires de la couche SQLite (comptes, sessions, conversations, partage)."""
import sys
from pathlib import Path

import sqlite3

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from back import db  # noqa: E402


@pytest.fixture(autouse=True)
def tmp_db(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    db.init()


def test_first_user_is_admin_and_second_is_not():
    a = db.create_user("a@test.tn", "Alice", "secret123")
    b = db.create_user("b@test.tn", "Bob", "secret123")
    ua = db.user_from_token(db.new_session(a))
    ub = db.user_from_token(db.new_session(b))
    assert ua["is_admin"] == 1 and ub["is_admin"] == 0


def test_password_is_hashed_and_checked():
    db.create_user("x@test.tn", "X", "motdepasse")
    assert db.check_user("x@test.tn", "motdepasse")["name"] == "X"
    assert db.check_user("x@test.tn", "mauvais") is None
    with db.db() as c:
        stored = c.execute("SELECT pw_hash FROM users").fetchone()[0]
    assert "motdepasse" not in stored


def test_duplicate_email_rejected():
    db.create_user("dup@test.tn", "A", "secret123")
    with pytest.raises(sqlite3.IntegrityError):
        db.create_user("DUP@test.tn", "B", "secret123")


def test_logout_invalidates_session():
    tok = db.new_session(db.create_user("s@test.tn", "S", "secret123"))
    assert db.user_from_token(tok)
    db.delete_session(tok)
    assert db.user_from_token(tok) is None


def test_conversations_are_per_user():
    a = db.create_user("a@test.tn", "A", "secret123")
    b = db.create_user("b@test.tn", "B", "secret123")
    db.save_conversation(a, {"id": "c1", "title": "Matières", "msgs": [], "updated": 1})
    assert [c["title"] for c in db.list_conversations(a)] == ["Matières"]
    assert db.list_conversations(b) == []
    db.delete_conversation(a, "c1")
    assert db.list_conversations(a) == []


def test_share_and_stats():
    sid = db.create_share("Titre", {"msgs": [{"role": "user", "content": "hi"}]})
    assert db.get_share(sid)["msgs"][0]["content"] == "hi"
    db.log_question(question="q", lang="fr", mode="chat", latency=1.2, sources=["matieres.pdf"])
    db.add_feedback(None, "q", "r", 1)
    s = db.admin_stats()
    assert s["questions"] == 1 and s["likes"] == 1 and len(s["per_day"]) == 14
    assert s["top_sources"][0]["source"] == "matieres.pdf"
