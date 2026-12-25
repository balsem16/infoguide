# =====================================================
# 🧠 InfoGuide — Moteur RAG
#   • Chroma persistante (pas de recalcul des embeddings à chaque lancement)
#   • Recherche hybride : sémantique (embeddings) + lexicale (BM25)
#   • Fusion par Reciprocal Rank Fusion (RRF) + re-ranking cross-encoder optionnel
# =====================================================
import json
import math
import os
import re
import shutil
import unicodedata
import warnings
from collections import Counter
from pathlib import Path
from typing import List

warnings.filterwarnings("ignore", message=".*Chroma.*deprecated.*")
from langchain_community.document_loaders import PyPDFLoader  # noqa: E402
from langchain_community.vectorstores import Chroma
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

BASE_DIR = Path(__file__).resolve().parents[1]
try:                                   # lit .env aussi quand rag.py est utilisé seul (python -m back.eval_rag)
    from dotenv import load_dotenv
    load_dotenv(BASE_DIR / ".env")
except ImportError:
    pass
PDF_FOLDER = BASE_DIR / "pdfs"
DATA_DIR = Path(os.getenv("INFOGUIDE_DATA_DIR", BASE_DIR / "data"))
CHROMA_DIR = DATA_DIR / "chroma"
MANIFEST = DATA_DIR / "index.json"
UPLOAD_FOLDER = Path(os.getenv("INFOGUIDE_UPLOAD_DIR", PDF_FOLDER / "uploads"))   # PDF ajoutés par les utilisateurs
PDF_FOLDER.mkdir(exist_ok=True)
UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)
DATA_DIR.mkdir(parents=True, exist_ok=True)

COLLECTION = "infoguide"
# Modèle multilingue par défaut : il retrouve bien mieux les questions reformulées en français (voir README)
EMBED_MODEL = os.getenv("EMBED_MODEL", "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")
RERANK_MODEL = os.getenv("RERANK_MODEL", "")  # ex: cross-encoder/mmarco-mMiniLMv2-L12-H384-v1

splitter = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=120)

# ---------------- Normalisation / tokenisation (BM25) ----------------
STOP = set("""le la les un une des de du d l et ou en au aux a à est sont pour par sur dans avec que qui quoi
quel quelle quels quelles ce cet cette ces se sa son ses il elle ils elles on je tu nous vous y ne pas plus
the of and to in is are what which how comment faut il peut""".split())


def norm(text: str) -> str:
    text = unicodedata.normalize("NFD", text.lower())
    return "".join(ch for ch in text if unicodedata.category(ch) != "Mn")


def tokenize(text: str) -> List[str]:
    return [w for w in re.findall(r"[a-z0-9؀-ۿ]{2,}", norm(text)) if w not in STOP]


class BM25:
    def __init__(self, docs: List[Document], k1=1.5, b=0.75):
        self.docs, self.k1, self.b = docs, k1, b
        self.toks = [Counter(tokenize(d.page_content)) for d in docs]
        self.lens = [sum(t.values()) for t in self.toks]
        self.avg = (sum(self.lens) / len(self.lens)) if self.lens else 1
        df = Counter(w for t in self.toks for w in t)
        n = len(docs)
        self.idf = {w: math.log(1 + (n - f + 0.5) / (f + 0.5)) for w, f in df.items()}

    def search(self, query: str, k: int):
        q = tokenize(query)
        scores = []
        for i, tf in enumerate(self.toks):
            s = 0.0
            for w in q:
                if w in tf:
                    f = tf[w]
                    s += self.idf[w] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * self.lens[i] / self.avg))
            if s > 0:
                scores.append((s, i))
        scores.sort(reverse=True)
        return [self.docs[i] for _, i in scores[:k]]


# ---------------- Chargement des PDF ----------------
def load_pdf(path: Path) -> List[Document]:
    pages = PyPDFLoader(str(path)).load()
    for d in pages:
        d.metadata = {"source": path.name, "page": int(d.metadata.get("page", 0)) + 1}
    return [c for c in splitter.split_documents(pages) if c.page_content.strip()]


def all_pdfs():
    """PDF de la base officielle + PDF ajoutés par les utilisateurs."""
    return sorted(PDF_FOLDER.glob("*.pdf")) + sorted(UPLOAD_FOLDER.glob("*.pdf"))


def _fingerprint():
    return {p.name: f"{int(p.stat().st_mtime)}-{p.stat().st_size}" for p in all_pdfs()}


def _key(d: Document):
    return (d.metadata.get("source"), d.metadata.get("page"), d.page_content[:120])


class RAG:
    def __init__(self, embed_model: str = None, persist: bool = True):
        """persist=False : index en mémoire, sans toucher à celui de l'application (pour les benchmarks)."""
        self.embed_model = embed_model or EMBED_MODEL
        print(f"⏳ Chargement du modèle d'embeddings : {self.embed_model}")
        self.embeddings = HuggingFaceEmbeddings(model_name=self.embed_model)
        self.reranker = None
        if RERANK_MODEL:
            try:
                from sentence_transformers import CrossEncoder
                self.reranker = CrossEncoder(RERANK_MODEL)
                print(f"✅ Re-ranker chargé : {RERANK_MODEL}")
            except Exception as e:
                print(f"⚠️ Re-ranker indisponible ({e}) — on garde la fusion RRF")
        if persist:
            self._load_or_build()
        else:
            self._build_in_memory()

    # ----- Index persistant -----
    def _load_or_build(self):
        fp = _fingerprint()
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.exists() else None
        if manifest and manifest.get("files") == fp and manifest.get("embed") == self.embed_model and CHROMA_DIR.exists():
            try:
                self.docs = [Document(page_content=c["text"], metadata=c["meta"]) for c in manifest["chunks"]]
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    self.db = Chroma(collection_name=COLLECTION, embedding_function=self.embeddings,
                                     persist_directory=str(CHROMA_DIR))
                if self.db._collection.count() == len(self.docs) and self.docs:
                    self.bm25 = BM25(self.docs)
                    print(f"⚡ Index chargé depuis le disque ({len(self.docs)} chunks) — aucun recalcul")
                    return
            except Exception as e:
                print(f"⚠️ Index illisible ({e}), reconstruction…")
        self.rebuild()

    @staticmethod
    def _load_all_pdfs():
        docs = []
        for pdf in all_pdfs():
            try:
                chunks = load_pdf(pdf)
                docs += chunks
                print(f"   📄 {pdf.name}: {len(chunks)} chunks")
            except Exception as e:
                print(f"   ⚠️ {pdf.name} illisible : {e}")
        if not docs:
            docs = [Document(page_content="Assistant pour l’ingénierie informatique",
                             metadata={"source": "défaut", "page": 0})]
        return docs

    def _build_in_memory(self):
        import tempfile
        docs = self._load_all_pdfs()
        with warnings.catch_warnings():               # dossier temporaire : l'index de l'app reste intact
            warnings.simplefilter("ignore")
            self.db = Chroma.from_documents(docs, self.embeddings, collection_name="bench",
                                            persist_directory=tempfile.mkdtemp(prefix="infoguide_bench_"))
        self.docs = docs
        self.bm25 = BM25(docs)

    def rebuild(self):
        print("🔨 Construction de l'index…")
        docs = self._load_all_pdfs()
        with warnings.catch_warnings():          # LangChainDeprecationWarning de Chroma : sans impact
            warnings.simplefilter("ignore")
            try:
                Chroma(collection_name=COLLECTION, embedding_function=self.embeddings,
                       persist_directory=str(CHROMA_DIR)).delete_collection()
            except Exception:
                shutil.rmtree(CHROMA_DIR, ignore_errors=True)
            self.db = Chroma.from_documents(docs, self.embeddings, collection_name=COLLECTION,
                                            persist_directory=str(CHROMA_DIR))
        self.docs = docs
        self.bm25 = BM25(docs)
        self._save_manifest()
        print(f"✅ Index prêt ({len(docs)} chunks) et sauvegardé dans data/")

    def _save_manifest(self):
        MANIFEST.write_text(json.dumps({
            "files": _fingerprint(), "embed": self.embed_model,
            "chunks": [{"text": d.page_content, "meta": d.metadata} for d in self.docs],
        }, ensure_ascii=False), encoding="utf-8")

    def add_pdf(self, path: Path) -> int:
        chunks = load_pdf(path)
        # si le fichier existait déjà, on retire ses anciens chunks
        old = [d for d in self.docs if d.metadata.get("source") == path.name]
        if old:
            try:
                self.db._collection.delete(where={"source": path.name})
            except Exception:
                pass
            self.docs = [d for d in self.docs if d.metadata.get("source") != path.name]
        if chunks:
            self.db.add_documents(chunks)
            self.docs += chunks
        self.bm25 = BM25(self.docs)
        self._save_manifest()
        return len(chunks)

    def remove_pdf(self, name: str) -> int:
        """Retire un PDF de l'index (chunks dans Chroma + BM25). Renvoie le nombre de chunks supprimés."""
        before = len(self.docs)
        try:
            self.db._collection.delete(where={"source": name})
        except Exception:
            pass
        self.docs = [d for d in self.docs if d.metadata.get("source") != name]
        self.bm25 = BM25(self.docs)
        self._save_manifest()
        return before - len(self.docs)

    def chunks_of(self, name: str) -> int:
        return sum(1 for d in self.docs if d.metadata.get("source") == name)

    def count(self) -> int:
        return len(self.docs)

    # ----- Recherche hybride -----
    def search(self, query: str, k: int = 4, mode: str = "hybrid") -> List[Document]:
        """mode = "hybrid" (défaut), "dense" (embeddings seuls) ou "bm25" (mots-clés seuls)."""
        pool = max(k * 3, 10)
        dense, sparse = [], []
        if mode in ("hybrid", "dense"):
            try:
                dense = self.db.similarity_search(query, k=pool)
            except Exception:
                dense = []
        if mode in ("hybrid", "bm25"):
            sparse = self.bm25.search(query, pool)
        if mode == "dense":
            return dense[:k]
        if mode == "bm25":
            return sparse[:k]

        scores, by_key = {}, {}
        for weight, ranked in ((1.0, dense), (1.0, sparse)):
            for rank, d in enumerate(ranked):
                key = _key(d)
                by_key[key] = d
                scores[key] = scores.get(key, 0) + weight / (60 + rank + 1)
        fused = [by_key[key] for key, _ in sorted(scores.items(), key=lambda x: -x[1])]

        if self.reranker and fused:
            cands = fused[: k * 3]
            ce = self.reranker.predict([(query, d.page_content) for d in cands])
            fused = [d for _, d in sorted(zip(ce, cands, strict=True), key=lambda x: -x[0])]
        return fused[:k]

    # ----- Universités (pour le comparateur) -----
    def university_details(self) -> List[dict]:
        """Fiches établissements extraites des PDF : nom, type, adresse, téléphone, spécialités."""
        from pypdf import PdfReader
        out, seen = [], set()
        for pdf in sorted(PDF_FOLDER.glob("*.pdf")):
            try:
                text = "\n".join(p.extract_text() or "" for p in PdfReader(pdf).pages)
            except Exception:
                continue
            for block in text.split("•")[1:]:
                if "Spécialités" not in block:
                    continue
                lines = []
                for x in block.strip().splitlines():
                    x = x.strip()
                    if x.endswith("?") or x.startswith("→"):     # fin de la fiche : une nouvelle question commence
                        break
                    if x:
                        lines.append(x)
                head = lines[0]
                low = " ".join(lines).lower()
                kind = "Privé" if "privée" in low or "privé" in head.lower() else "Public" if "publique" in low else None
                name = re.sub(r"\s*\((Publique|Privée)\)\s*$", "", head, flags=re.I)
                name = re.sub(r"\s*[–-]\s*Université privée\s*$", "", name, flags=re.I).strip()
                full = None
                m = re.match(r"^(.*?)\s*\((.+)\)$", name)
                if m:
                    name, full = m.group(1).strip(), m.group(2).strip()
                body = " ".join(lines[1:])

                def field(label, body=body):
                    m2 = re.search(label + r"\s*:\s*(.+?)(?=\s+(?:Adresse|Téléphone|Spécialités|Concours)\s*:|$)", body)
                    return m2.group(1).strip(" .") if m2 else None

                address = field("Adresse") or (lines[1] if len(lines) > 1 and ":" not in lines[1] else None)
                specs = [x.strip(" .") for x in re.split(r",", field("Spécialités") or "") if x.strip(" .")]
                if name.lower() in seen:
                    continue
                seen.add(name.lower())
                out.append({"name": name, "full_name": full, "type": kind, "address": address,
                            "phone": field("Téléphone"), "specialties": specs, "source": pdf.name})
        return out

    def universities(self) -> List[str]:
        names = []
        for d in self.docs:
            for m in re.finditer(r"•\s*([^\n•]+?)\s*(?:\(|–|-\s|\n)", d.page_content):
                n = m.group(1).strip(" .")
                if 3 < len(n) < 70 and n not in names:
                    names.append(n)
        return names
