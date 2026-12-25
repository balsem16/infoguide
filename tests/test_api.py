"""
Tests de bout en bout de l'API FastAPI, sans réseau :
le LLM (Groq), les embeddings (Hugging Face) et Chroma sont remplacés par des doubles de test.
"""
import importlib
import json
import sys
import time
import types
from pathlib import Path

import pytest

for mod in ("fastapi", "httpx", "langchain_core", "langchain_community", "langchain_text_splitters", "pypdf"):
    pytest.importorskip(mod)

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


# ---------------------------------------------------------------- doubles de test
class FakeLLM:
    def __init__(self, **kw):
        self.model = kw.get("model_name")

    @staticmethod
    def _answer(messages):
        text = json.dumps(messages, default=str)
        if "tableau JSON de 3" in text:
            return '["Question 1 ?", "Question 2 ?", "Question 3 ?"]'
        if "objet JSON valide" in text:
            return ('{"profil": "Profil test", "resume": "r", "specialites": [{"nom": "IA", "score": 90, "pourquoi": "p"}],'
                    ' "universites": [], "metiers": [], "competences": [], "conseils": []}')
        if "Note la" in text:
            return "4"
        return "## Réponse\n\nLes matières sont **programmation** et **mathématiques**."

    def invoke(self, messages):
        from langchain_core.messages import AIMessage
        return AIMessage(content=self._answer(messages))

    def stream(self, messages):
        from langchain_core.messages import AIMessageChunk
        for word in self._answer(messages).split(" "):
            yield AIMessageChunk(content=word + " ")


class FakeChroma:
    store = {}

    def __init__(self, collection_name="x", embedding_function=None, persist_directory=None):
        self.name = collection_name
        self.docs = FakeChroma.store.setdefault(collection_name, [])
        self._collection = types.SimpleNamespace(count=lambda: len(self.docs), delete=self._delete)

    def _delete(self, where):
        self.docs[:] = [d for d in self.docs if d.metadata.get("source") != where["source"]]

    @classmethod
    def from_documents(cls, documents, embedding, collection_name="x", persist_directory=None, **kw):
        Path(persist_directory).mkdir(parents=True, exist_ok=True)
        obj = cls(collection_name)
        obj.docs[:] = list(documents)
        return obj

    def delete_collection(self):
        FakeChroma.store.pop(self.name, None)

    def add_documents(self, docs):
        self.docs += docs

    def similarity_search(self, query, k=4):
        words = set(query.lower().split())
        return sorted(self.docs, key=lambda d: -len(words & set(d.page_content.lower().split())))[:k]


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("infoguide")
    mp = pytest.MonkeyPatch()
    for key, value in {"GROQ_API_KEY": "gsk_test_dummy", "INFOGUIDE_DATA_DIR": str(tmp / "data"),
                       "INFOGUIDE_LOG_DIR": str(tmp / "logs"), "INFOGUIDE_UPLOAD_DIR": str(tmp / "uploads"), "INFOGUIDE_SKIP_MODEL_CHECK": "1",
                       "RATE_LIMIT": "1000", "EVAL_PAUSE": "0", "ADMIN_EMAIL": "", "UPLOAD_ADMIN_ONLY": "0"}.items():
        mp.setenv(key, value)
    groq = types.ModuleType("langchain_groq")
    groq.ChatGroq = FakeLLM
    hf = types.ModuleType("langchain_huggingface")
    hf.HuggingFaceEmbeddings = lambda **kw: None
    mp.setitem(sys.modules, "langchain_groq", groq)
    mp.setitem(sys.modules, "langchain_huggingface", hf)
    import langchain_community.vectorstores as vs
    mp.setattr(vs, "Chroma", FakeChroma)
    import back
    for name in ("backend", "rag", "db", "eval_rag"):     # repartir de modules neufs (env de test)
        sys.modules.pop(f"back.{name}", None)
        if hasattr(back, name):
            delattr(back, name)
    backend = importlib.import_module("back.backend")
    from fastapi.testclient import TestClient
    with TestClient(backend.app) as c:
        c.backend = backend
        yield c
    mp.undo()


def register(client, email, name="Test"):
    r = client.post("/auth/register", json={"email": email, "name": name, "password": "secret123"})
    assert r.status_code == 200, r.text
    return {"Authorization": "Bearer " + r.json()["token"]}, r.json()["user"]


# ---------------------------------------------------------------- tests
def test_health(client):
    r = client.get("/health").json()
    assert r["status"] == "ok" and r["chunks"] > 0


def test_ask_returns_answer_with_sources(client):
    r = client.post("/ask", json={"question": "Quelles matières vais-je étudier ?"}).json()
    assert "programmation" in r["answer"]
    assert r["sources"] and {"source", "page", "extrait", "user_doc"} <= set(r["sources"][0])
    assert not any(x["user_doc"] for x in r["sources"])          # base officielle : pas affichée côté interface


def test_stream_event_order(client):
    r = client.post("/ask/stream", json={"question": "Quelles matières ?", "lang": "fr"})
    events = [json.loads(line)["type"] for line in r.text.splitlines() if line.strip()]
    assert events[0] == "sources" and events[-1] == "done"
    assert "token" in events and "meta" in events and "followups" in events


def test_followups_can_be_disabled(client):
    r = client.post("/ask/stream", json={"question": "Quelles matières ?", "followups": False})
    assert "followups" not in r.text


def test_compare_mode(client):
    r = client.post("/ask", json={"question": "Compare", "mode": "compare", "items": ["ESPRIT", "Université de la Manouba"]})
    assert r.status_code == 200 and r.json()["sources"]


def test_quiz_returns_profile(client):
    r = client.post("/quiz", json={"answers": {"Maths ?": "J'adore"}}).json()
    assert r["profil"] == "Profil test" and r["specialites"][0]["score"] == 90


def test_university_details_parsed_from_pdf(client):
    unis = client.get("/universities/details").json()["universities"]
    names = {u["name"] for u in unis}
    assert {"ESPRIT", "Université de la Manouba"} <= names
    esprit = next(u for u in unis if u["name"] == "ESPRIT")
    assert esprit["type"] == "Privé" and "Big Data" in esprit["specialties"]


def test_auth_and_conversations(client):
    h1, u1 = register(client, "first@test.tn")
    h2, u2 = register(client, "second@test.tn")
    assert u1["is_admin"] and not u2["is_admin"]
    assert client.get("/conversations").status_code == 401
    client.put("/conversations/c1", json={"title": "Ma discussion", "msgs": [], "updated": 1}, headers=h1)
    assert [c["title"] for c in client.get("/conversations", headers=h1).json()["conversations"]] == ["Ma discussion"]
    assert client.get("/conversations", headers=h2).json()["conversations"] == []
    assert client.post("/auth/login", json={"email": "first@test.tn", "password": "faux"}).status_code == 401


def test_admin_routes_are_protected(client):
    h, _ = register(client, "notadmin@test.tn")
    assert client.get("/admin/stats").status_code == 401
    assert client.get("/admin/stats", headers=h).status_code == 403


def test_admin_eval_includes_ablation(client):
    h = {"Authorization": "Bearer " + client.post("/auth/login", json={"email": "first@test.tn", "password": "secret123"}).json()["token"]}
    r = client.post("/admin/eval", headers=h).json()
    assert r["summary"]["n"] >= 10
    assert set(r["ablation"]) == {"direct", "paraphrase"}
    assert {"dense", "bm25", "hybrid"} <= set(r["ablation"]["paraphrase"])
    assert r["ablation"]["paraphrase"]["_n"] >= 5


def test_upload_rejects_non_pdf_and_path_traversal(client):
    assert client.post("/upload?filename=x.txt", content=b"hello").status_code == 400
    assert client.post("/upload?filename=x.pdf", content=b"not a pdf").status_code == 400
    assert client.get("/documents/..%2F.env").status_code == 404


def test_user_documents_are_separate_from_the_knowledge_base(client):
    pdf = (ROOT / "pdfs" / "matieres.pdf").read_bytes()
    h, _ = register(client, "docs@test.tn")
    # la base officielle n'apparaît pas dans « mes documents »
    assert client.get("/documents?mine=true", headers=h).json()["documents"] == []
    # un nom déjà pris par la base est refusé
    assert client.post("/upload?filename=matieres.pdf", content=pdf, headers=h).status_code == 409
    r = client.post("/upload?filename=mon_cours.pdf", content=pdf, headers=h)
    assert r.status_code == 200 and r.json()["chunks"] > 0
    mine = client.get("/documents?mine=true", headers=h).json()["documents"]
    assert [d["name"] for d in mine] == ["mon_cours.pdf"] and mine[0]["chunks"] > 0
    assert "mon_cours.pdf" not in [d["name"] for d in client.get("/documents").json()["documents"]]
    # le PDF n'est téléchargeable que par son propriétaire
    assert client.get("/documents/mon_cours.pdf").status_code == 404
    assert client.get("/documents/mon_cours.pdf", headers=h).status_code == 200
    assert client.get("/documents/mon_cours.pdf?t=" + h["Authorization"].split()[1]).status_code == 200
    # les réponses tirées de ce PDF sont marquées comme venant des documents de l'utilisateur
    srcs = client.post("/ask", json={"question": "Quelles matières étudier ?", "k": 6}, headers=h).json()["sources"]
    assert any(x["source"] == "mon_cours.pdf" and x["user_doc"] for x in srcs)
    # un autre utilisateur (ou un invité) ne le voit pas, ne s'en sert pas dans ses réponses et ne peut pas le supprimer
    h2, _ = register(client, "other@test.tn")
    for hh in (h2, {}):
        srcs = client.post("/ask", json={"question": "Quelles matières étudier ?", "k": 6}, headers=hh).json()["sources"]
        assert all(x["source"] != "mon_cours.pdf" for x in srcs)
    assert client.get("/documents/mon_cours.pdf", headers=h2).status_code == 404
    assert client.get("/documents?mine=true", headers=h2).json()["documents"] == []
    assert client.delete("/documents/mon_cours.pdf", headers=h2).status_code == 403
    # les documents de la base ne sont pas supprimables
    assert client.delete("/documents/matieres.pdf", headers=h).status_code == 404
    # suppression par son propriétaire : retiré de l'index
    before = client.get("/health").json()["chunks"]
    assert client.delete("/documents/mon_cours.pdf", headers=h).status_code == 200
    assert client.get("/health").json()["chunks"] < before
    assert client.get("/documents?mine=true", headers=h).json()["documents"] == []


def test_share_roundtrip(client):
    sid = client.post("/share", json={"title": "T", "msgs": [{"role": "user", "content": "salut"}]}).json()["id"]
    assert client.get(f"/api/share/{sid}").json()["msgs"][0]["content"] == "salut"


def test_rate_limit(client):
    b = client.backend
    old = b.RATE_LIMIT
    b.RATE_LIMIT, _ = 2, b._hits.clear()
    try:
        codes = [client.post("/ask", json={"question": "q"}, headers={"X-Forwarded-For": "8.8.8.8"}).status_code
                 for _ in range(3)]
        assert codes == [200, 200, 429]
        # un autre visiteur n'est pas bloqué
        assert client.post("/ask", json={"question": "q"}, headers={"X-Forwarded-For": "1.1.1.1"}).status_code == 200
    finally:
        b.RATE_LIMIT = old
        b._hits.clear()
        time.sleep(0)


def test_visible_text_strips_br_and_think(client):
    from back.backend import visible_text, clean
    assert clean("<think>x</think>A<br>B<br/>C") == "A ; B ; C"
    # une balise coupée en fin de flux est retenue, puis remplacée une fois complète
    assert visible_text("Points forts : IA<b") == "Points forts : IA"
    assert visible_text("Points forts : IA<br>Réseaux") == "Points forts : IA ; Réseaux"


def test_split_questions(client):
    from back.backend import split_questions
    msg = "Combien d'années pour devenir ingénieur ? · Quels sont les concours nationaux ? · Et en 2026 ?"
    assert split_questions(msg) == ["Combien d'années pour devenir ingénieur ?", "Quels sont les concours nationaux ?",
                                    "Et en 2026 ?"]
    assert split_questions("Quelles matières vais-je étudier ?") == ["Quelles matières vais-je étudier ?"]


def test_multi_question_message_is_answered(client):
    r = client.post("/ask", json={"question": "Quelles matières étudier ? · Quels débouchés après le diplôme ?"})
    assert r.status_code == 200 and r.json()["answer"]


def test_detect_lang():
    from back.backend import detect_lang
    assert detect_lang("9addech men 3am bech nwalli ingénieur ?") == "tn"
    assert detect_lang("win na9ra licence informatique fi tounes ?") == "tn"
    assert detect_lang("Can I work abroad after computer engineering?") == "en"
    assert detect_lang("ما هو نظام إمد؟") == "ar"
    assert detect_lang("Quel concours pour entrer à l'ESSAI ?") == "fr"


def test_fallback_switches_to_backup_model():
    from back.backend import Fallback

    class Broken:
        def invoke(self, m):
            raise RuntimeError("429 rate limit")

        def stream(self, m):
            raise RuntimeError("429 rate limit")
            yield

    class Ok:
        def invoke(self, m):
            return "ok"

        def stream(self, m):
            yield "o"
            yield "k"

    f = Fallback(Broken(), Ok())
    assert f.invoke([]) == "ok"
    assert "".join(f.stream([])) == "ok"


def test_glossary_fr():
    from back.backend import glossary_fr
    assert glossary_fr("9addech men 3am bech nwalli ingénieur ?") == "combien men ans bech devenir ingénieur ?"


def test_admin_eval_in_background(client):
    import time as _t
    h = {"Authorization": "Bearer " + client.post("/auth/login", json={"email": "first@test.tn", "password": "secret123"}).json()["token"]}
    assert client.post("/admin/eval?background=true", headers=h).json()["running"] is True
    for _ in range(100):
        st = client.get("/admin/eval/status", headers=h).json()
        if not st["running"]:
            break
        _t.sleep(0.05)
    assert not st["running"] and st["error"] is None and st["done"] == st["total"] > 0


def test_eval_stops_calling_the_model_after_daily_quota():
    from back import eval_rag
    calls = {"n": 0}

    class Quota:
        def invoke(self, m):
            calls["n"] += 1
            raise RuntimeError("Rate limit reached ... on tokens per day (TPD): Limit 200000")

    class R:
        def search(self, q, k=6, mode="hybrid"):
            return []

    out = eval_rag.run_eval(R(), Quota(), Quota(), "x", pause=0)
    assert out["summary"]["daily_quota"] and out["summary"]["errors"] == out["summary"]["n"]
    assert calls["n"] == 1          # un seul appel, puis plus aucun
