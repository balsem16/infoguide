# =====================================================
# 📏 InfoGuide — Évaluation du RAG
#   Métriques : Hit@k (bonne source retrouvée), MRR, couverture des mots-clés,
#   note LLM-juge (1 à 5) et latence.
#   CLI :  python -m back.eval_rag
# =====================================================
import json
import re
import time
from pathlib import Path

TESTSET = Path(__file__).resolve().parents[1] / "eval" / "testset.json"
MULTILINGUAL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
ENGLISH = "sentence-transformers/all-MiniLM-L6-v2"

JUDGE = """Tu es un évaluateur strict. Note la RÉPONSE à la QUESTION de 1 à 5
(5 = exacte, complète et fidèle au contexte ; 1 = fausse ou hors sujet).
Éléments attendus : {keywords}
QUESTION : {question}
RÉPONSE : {answer}
Réponds UNIQUEMENT par le chiffre."""


def _norm(s: str) -> str:
    import unicodedata
    s = unicodedata.normalize("NFD", s.lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def retrieval_ablation(rag, k: int = 4, kind: str = None):
    """Compare les 3 stratégies de recherche (sans LLM) : embeddings seuls, BM25 seul, hybride RRF.
    kind = "direct" (questions qui reprennent les mots des documents), "paraphrase" (reformulées) ou None (toutes)."""
    tests = json.loads(TESTSET.read_text(encoding="utf-8"))
    if kind:
        tests = [t for t in tests if t.get("type", "direct") == kind]
    out = {"_n": len(tests), "_k": k}
    for mode in ("dense", "bm25", "hybrid"):
        hits, rr, t0 = 0, 0.0, time.time()
        for t in tests:
            srcs = [d.metadata.get("source") for d in rag.search(t["question"], k=k, mode=mode)]
            rank = next((i + 1 for i, s in enumerate(srcs) if s == t["source"]), None)
            hits += rank is not None
            rr += 1 / rank if rank else 0
        n = len(tests) or 1
        out[mode] = {"hit_rate": round(hits / n, 3), "mrr": round(rr / n, 3),
                     "ms_per_query": round(1000 * (time.time() - t0) / n, 1)}
    return out


class DailyQuota(Exception):
    """Quota de tokens du jour épuisé : inutile de réessayer avant le lendemain."""


def _daily(e: Exception) -> bool:
    msg = str(e).lower()
    return "per day" in msg or "(tpd)" in msg or "tokens per day" in msg


def _call(model, messages, tries: int = 5, wait: float = 15.0):
    """Appel au modèle avec nouvelles tentatives : 29 questions d'affilée dépassent vite le quota
    par minute de Groq (erreur 429) ; on patiente au lieu de compter une réponse vide."""
    for i in range(tries):
        try:
            return model.invoke(messages).content
        except Exception as e:
            if _daily(e):
                raise DailyQuota(str(e)) from e
            if i == tries - 1:
                raise
            # Quota par minute : la fenêtre de Groq dure 60 s, on attend 15 s, 30 s, 45 s, 60 s.
            time.sleep(min(wait * (i + 1), 60) if "429" in str(e) or "rate" in str(e).lower() else 1)


def run_eval(rag, llm, judge_llm, system_prompt: str, k: int = 6, get_docs=None, pause: float = 0.5, on_progress=None):
    """get_docs(question) → extraits : la même recherche que l'application (traduction, sigles…).
    Par défaut, la recherche hybride seule."""
    from langchain_core.messages import SystemMessage, HumanMessage
    tests = json.loads(TESTSET.read_text(encoding="utf-8"))
    rows = []
    quota_msg = None                       # dès que le quota du jour est épuisé, on ne mesure plus que la recherche
    for i, t in enumerate(tests):
        if on_progress:
            on_progress(i, len(tests))
        t0 = time.time()
        docs = get_docs(t["question"]) if get_docs else rag.search(t["question"], k=k)
        srcs = [d.metadata.get("source") for d in docs]
        rank = next((i + 1 for i, s in enumerate(srcs) if s == t["source"]), None)
        context = "\n\n".join(d.page_content for d in docs)
        try:
            if quota_msg:
                raise DailyQuota(quota_msg)
            answer = _call(llm, [SystemMessage(content=system_prompt),
                                 HumanMessage(content=f"CONTEXTE :\n{context}\n\nQUESTION :\n{t['question']}")])
            error = False
        except DailyQuota as e:
            quota_msg = str(e)
            answer, error = f"ERREUR (quota du jour) : {e}", True
        except Exception as e:
            answer, error = f"ERREUR: {e}", True
        latency = round(time.time() - t0, 2)
        kw = [w for w in t["keywords"] if _norm(w) in _norm(answer)]
        try:
            j = _call(judge_llm, JUDGE.format(keywords=", ".join(t["keywords"]), question=t["question"],
                                              answer=answer[:2000])) if not error else ""
            score = int(re.search(r"[1-5]", j).group()) if j else None
        except DailyQuota as e:
            quota_msg, score = str(e), None
        except Exception:
            score = None
        if not quota_msg:
            time.sleep(pause)
        rows.append({
            "question": t["question"], "expected": t["source"], "retrieved": srcs,
            "hit": rank is not None, "rr": round(1 / rank, 3) if rank else 0,
            "keyword_recall": round(len(kw) / len(t["keywords"]), 2), "judge": score,
            "latency": latency, "answer": answer[:600], "error": error,
        })
    n = len(rows) or 1
    judged = [r["judge"] for r in rows if r["judge"]]
    summary = {
        "n": len(rows), "k": k,
        "hit_rate": round(sum(r["hit"] for r in rows) / n, 3),
        "mrr": round(sum(r["rr"] for r in rows) / n, 3),
        "keyword_recall": round(sum(r["keyword_recall"] for r in rows) / n, 3),
        "judge_avg": round(sum(judged) / len(judged), 2) if judged else None,
        "latency_avg": round(sum(r["latency"] for r in rows) / n, 2),
        "errors": sum(r["error"] for r in rows),
        "daily_quota": bool(quota_msg),
    }
    ablation = {kind: retrieval_ablation(rag, k, kind) for kind in ("direct", "paraphrase")}
    return {"summary": summary, "rows": rows, "ablation": ablation}


def print_ablation(ab, title="toutes les questions"):
    print(f"\n🔎 {title} · {ab['_n']} questions · top-{ab['_k']}")
    print(f"  {'Stratégie':<13}{'Hit@k':>8}{'MRR':>8}{'ms/requête':>13}")
    names = {"dense": "Embeddings", "bm25": "BM25", "hybrid": "Hybride RRF"}
    for mode in ("dense", "bm25", "hybrid"):
        r = ab[mode]
        print(f"  {names[mode]:<13}{r['hit_rate']:>8.0%}{r['mrr']:>8.3f}{r['ms_per_query']:>13}")


if __name__ == "__main__":
    # Évaluation en ligne de commande (sans lancer le serveur)
    #   python -m back.eval_rag              → évaluation complète (appelle Groq)
    #   python -m back.eval_rag --retrieval  → comparaison des recherches seulement (rapide, sans Groq)
    import sys
    if "--retrieval" in sys.argv:
        # Compare le modèle de l'app et un modèle multilingue, sans modifier l'index de l'application.
        from back.rag import RAG, EMBED_MODEL
        k = int(sys.argv[sys.argv.index("--k") + 1]) if "--k" in sys.argv else 4
        models = [EMBED_MODEL]
        if "--only-current" not in sys.argv:        # comparaison avant / après : anglais vs multilingue
            models.append(ENGLISH if EMBED_MODEL == MULTILINGUAL else MULTILINGUAL)
        for i, model in enumerate(models):
            print(f"\n{'=' * 70}\n🧠 Modèle d'embeddings : {model}"
                  + ("  (modèle actuel de l'app)" if i == 0 else "  (test, index en mémoire)"))
            if i > 0:
                print("   1re fois : téléchargement du modèle, patiente un peu…")
            r = RAG(embed_model=model, persist=(i == 0))
            print_ablation(retrieval_ablation(r, k, "direct"), "Questions directes (mêmes mots que les PDF)")
            print_ablation(retrieval_ablation(r, k, "paraphrase"), "Questions reformulées (autres mots)")
        sys.exit(0)
    from back import backend as b
    res = run_eval(b.rag, b.llm, b.llm_fast, b.SYSTEM_PROMPT.format(lang_rule=b.LANG_RULES["fr"], extra=""))
    b.db.save_eval(res)
    print_ablation(res["ablation"]["direct"], "Questions directes")
    print_ablation(res["ablation"]["paraphrase"], "Questions reformulées")
    print("\n📏 Résultats de l'évaluation RAG")
    for key, v in res["summary"].items():
        print(f"  {key:16} {v}")
    print("\n  Détail :")
    for r in res["rows"]:
        print(f"  {'✅' if r['hit'] else '❌'} juge={r['judge']} kw={r['keyword_recall']:.0%}  {r['question']}")
