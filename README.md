<div align="center">

<img src="docs/banner.jpg" alt="InfoGuide — AI orientation assistant for computer engineering studies in Tunisia" width="100%">

# 🧭 InfoGuide

**An AI orientation assistant that helps students choose their path in computer engineering in Tunisia.**
It answers from official documents, matches students to a specialty with a quiz, and compares schools side by side.

[![CI](https://github.com/balsem16/infoguide/actions/workflows/ci.yml/badge.svg)](https://github.com/balsem16/infoguide/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?logo=streamlit&logoColor=white)
![LangChain](https://img.shields.io/badge/LangChain-1C3C3C?logo=langchain&logoColor=white)
![ChromaDB](https://img.shields.io/badge/ChromaDB-vector%20store-8b5cf6)
![Groq](https://img.shields.io/badge/LLM-Groq-f55036)
![License](https://img.shields.io/badge/License-MIT-yellow.svg)

[Features](#-features) · [Screenshots](#-screenshots) · [Architecture](#-architecture) · [Quick start](#-quick-start) · [Evaluation](#-rag-evaluation) · [Version française](README.fr.md)

</div>

---

## 💡 Why InfoGuide?

Every year, thousands of Tunisian students hesitate between computer engineering tracks and schools. The information is scattered and often out of date, and generic chatbots make things up.
InfoGuide answers **only from a curated knowledge base** of PDF documents. When the documents don't cover a question, it says so. Users can add their own PDFs, and answers drawn from them show the file and page they come from.

## ✨ Features

| | |
|---|---|
| 💬 **Grounded chat** | Answers stream token by token, grounded in the knowledge base, with suggested follow-up questions. The internal knowledge-base files stay hidden; when an answer uses the user's own PDFs, the file, page and exact extracts are shown |
| 🎛️ **Answer settings** | Number of extracts retrieved and follow-ups on/off, set per user |
| 🧭 **Orientation quiz** | 7 questions produce a profile, recommended specialties with a match score, suitable schools, careers and an action plan, downloadable as a printable report |
| ⚖️ **School comparator** | School cards (public/private, address, specialties) extracted from the PDFs, with filters. Pick 2 to 4 and get a comparison table plus a recommendation |
| 🌍 **4 languages** | French, English, Arabic and **Tunisian Derja** (Latin script), detected automatically. Questions are translated to French for retrieval, and the answer comes back in the user's language |
| 🖼️ **Vision** | Attach a transcript or a timetable: a multimodal model (Qwen 3.8 on Groq) reads it |
| 🎤 **Voice input** | Speech-to-text with Whisper (Groq) |
| 🗂️ **Conversation history** | Grouped by date, searchable, pin / rename / delete. Synced to the database when logged in |
| 🔐 **Accounts** | Sign-up / login, PBKDF2-hashed passwords, session tokens |
| 📊 **Admin dashboard** | Usage KPIs, 14-day activity, languages, most-cited documents, satisfaction, one-click RAG evaluation |
| 📂 **My documents** | Each user adds their own PDFs (a course, a school brochure…): they are chunked, embedded and used in answers right away. The page lists only the user's own files, which they can delete; the official knowledge base stays hidden |
| 📤 **Export & share** | Markdown, print-ready page (PDF), read-only share link |
| ℹ️ **About page** | Explains the RAG pipeline step by step, with the architecture diagram, live stats and the tech stack |

## 📸 Screenshots

<table>
<tr>
<td width="50%"><img src="docs/screenshots/home.png" alt="Home"><br><sub><b>Home</b>: starters, quiz and comparator shortcuts</sub></td>
<td width="50%"><img src="docs/screenshots/chat.png" alt="Chat"><br><sub><b>Chat</b>: Markdown answer, follow-ups, feedback</sub></td>
</tr>
<tr>
<td><img src="docs/screenshots/quiz-result.png" alt="Quiz result"><br><sub><b>Orientation quiz</b>: profile, specialties, schools, action plan</sub></td>
<td><img src="docs/screenshots/comparison.png" alt="Comparison"><br><sub><b>Comparator</b>: side-by-side table and recommendation</sub></td>
</tr>
<tr>
<td><img src="docs/screenshots/comparator.png" alt="School cards"><br><sub><b>School cards</b>: type, address and specialties extracted from the documents, with filters</sub></td>
<td><img src="docs/screenshots/about.png" alt="About"><br><sub><b>About</b>: how the RAG pipeline works, live stats, stack</sub></td>
</tr>
<tr>
<td><img src="docs/screenshots/admin-dashboard.png" alt="Admin dashboard"><br><sub><b>Admin dashboard</b>: usage, quality and RAG evaluation</sub></td>
<td><img src="docs/screenshots/knowledge-base.png" alt="My documents"><br><sub><b>My documents</b>: the user's own PDFs, added and deleted live</sub></td>
</tr>
</table>

> A second front-end written in plain HTML/CSS/JS is also served by FastAPI at `http://127.0.0.1:8000` ([preview](docs/screenshots/web-ui.png)).

## 🏗️ Architecture

```mermaid
flowchart LR
    subgraph UI["Front-ends"]
        ST["🎈 Streamlit<br/>front/frontend.py"]
        WEB["🌐 HTML / JS<br/>front/index.html"]
    end

    subgraph API["⚡ FastAPI · back/backend.py"]
        R["/ask/stream · /quiz · /transcribe<br/>/universities/details · /auth<br/>/conversations · /admin"]
        RL["Rate limiting · logging"]
    end

    subgraph RAG["🧠 Hybrid RAG · back/rag.py"]
        SPLIT["PDF → chunks<br/>(800 / 120)"]
        DENSE["Multilingual embeddings<br/>+ ChromaDB (persistent)"]
        BM25["BM25<br/>(keywords)"]
        RRF["Reciprocal Rank Fusion<br/>(+ optional cross-encoder)"]
    end

    DB[("🗄️ SQLite<br/>users · history · logs<br/>feedback · evals")]
    LLM["🚀 Groq<br/>GPT-OSS · Qwen vision · Whisper"]
    PDF[["📄 pdfs/"]]

    ST & WEB -->|HTTP / NDJSON stream| R
    R --> RRF
    PDF --> SPLIT --> DENSE & BM25
    DENSE & BM25 --> RRF
    R -->|context + history + language| LLM
    R <--> DB
```

**What happens when a question comes in**

1. **Hybrid retrieval.** Semantic search (multilingual embeddings, `paraphrase-multilingual-MiniLM-L12-v2`, in ChromaDB) and lexical search (BM25) run in parallel, and *Reciprocal Rank Fusion* merges the two rankings. BM25 catches exact names such as *ESPRIT* or *Tek-Up* that embeddings sometimes miss.
2. **Conversational memory.** A short follow-up like *"and abroad?"* is expanded with the previous question before retrieval, and the last 8 turns go to the LLM.
3. **Grounded generation.** The system prompt requires the model to use the retrieved context, to admit when an answer isn't in it, and never to invent addresses, phone numbers or figures.
4. **Streaming.** The backend sends NDJSON events in order: `sources` → `token`… → `meta` → `followups` → `done`.
5. **Model resilience.** At startup the backend asks Groq which models the account can use and picks the first one available (`gpt-oss-120b` → `gpt-oss-20b` → `qwen3-32b` → …), and the same for vision. If the large model hits its rate limit mid-request, the answer switches at once to the smaller one instead of waiting. A model being retired does not break the app.
6. **Precise lookups.** Acronyms in the question (ESSAI, ENSI, SUP'COM…) pull in the extracts that name them, which semantic search alone often misses.
7. **Private documents.** PDFs a user uploads are only used in that user's answers and can only be downloaded by them.

## 🚀 Quick start

**Prerequisites:** Python 3.10+ and a free [Groq API key](https://console.groq.com/keys).

```bash
git clone https://github.com/balsem16/infoguide.git
cd infoguide
python -m venv venv
# Windows: venv\Scripts\activate   ·   macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # then put your GROQ_API_KEY in .env
```

Run the two services in two terminals:

```bash
uvicorn back.backend:app --reload      # API + RAG    → http://127.0.0.1:8000  (docs: /docs)
streamlit run front/frontend.py        # interface    → http://localhost:8501
```

On Windows you can also double-click **`lancer.bat`**, which starts both and opens the browser.

> The **first account created becomes the administrator** and gets the Admin tab.

### 🐳 Docker

One image runs everything: nginx serves Streamlit on `/` and the API on `/api`.

```bash
docker compose up --build              # → http://localhost:7860   (API docs: /api/docs)
```

### 🤗 Deploy a public demo (Hugging Face Spaces, free)

```bash
pip install huggingface_hub
python deploy/deploy_hf.py --admin-email you@example.com
```

The script creates the Space, stores `GROQ_API_KEY` from `.env` as a **secret** (it is never uploaded), sends the code and prints the public URL. Run it again to update the demo. In demo mode, each visitor's guest history stays in their own session, only `ADMIN_EMAIL` gets the Admin tab and can upload PDFs, and a daily quota (`DAILY_LIMIT`) protects the API key. A `render.yaml` blueprint for **Render** is included too.

### ⚙️ Configuration (`.env`)

| Variable | Default | Role |
|---|---|---|
| `GROQ_API_KEY` | *required* | Groq API key |
| `GROQ_MODEL` | auto | Force a text model |
| `GROQ_VISION_MODEL` | auto (`qwen/qwen3.8-27b`…) | Image understanding |
| `GROQ_STT_MODEL` | `whisper-large-v3-turbo` | Speech-to-text |
| `RERANK_MODEL` | *(off)* | e.g. `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1` |
| `RATE_LIMIT` | `20` | AI requests per minute per IP |
| `DAILY_LIMIT` | `0` (off) | Max questions per day for the whole app |
| `ADMIN_EMAIL` | *(first account)* | The only account that becomes admin |
| `UPLOAD_ADMIN_ONLY` | `0` | Restrict PDF upload to the admin |
| `INFOGUIDE_LOCAL` | `1` | `0` = public multi-user demo (no shared files) |
| `FOLLOWUPS` | `1` | Generate follow-up questions |

## 📏 RAG evaluation

Quality is measured on a test set ([`eval/testset.json`](eval/testset.json)): 29 questions with their expected source and keywords, of which 18 reuse the documents' wording (*direct*) and 11 are reworded with different vocabulary (*paraphrased*). You can run it from the Admin dashboard or from the command line:

```bash
python -m back.eval_rag --retrieval    # retrieval only, no LLM call: a few seconds
python -m back.eval_rag                # full evaluation with the LLM judge
```

The retrieval benchmark compares **embeddings only**, **BM25 only** and the **hybrid RRF fusion** on the same questions (Hit@k, MRR, latency), separately for direct and paraphrased questions.

### Step 1: choosing the embedding model (4 documents, 20 questions, top-4)

The benchmark was run with two embedding models: the English `all-MiniLM-L6-v2` (first version) and the multilingual `paraphrase-multilingual-MiniLM-L12-v2` (current default).

| Questions | Strategy | English model<br>Hit@4 · MRR | **Multilingual model**<br>Hit@4 · MRR |
|---|---|---|---|
| Direct (12) | Embeddings only | 100% · 0.708 | 83% · 0.771 |
| | BM25 only | 100% · 1.000 | 100% · 1.000 |
| | **Hybrid (RRF)** | 100% · 0.958 | **100% · 1.000** |
| Paraphrased (8) | Embeddings only | 50% · 0.260 | 88% · 0.531 |
| | BM25 only | 38% · 0.375 | 38% · 0.375 |
| | **Hybrid (RRF)** | 62% · 0.333 | **88% · 0.531** |

**What it shows**

1. **Finding.** With the English model, every strategy was weak on reworded questions (at most 5 of 8 found).
2. **Hypothesis.** The embedding model is English-only while the questions and documents are in French.
3. **Test.** Switching to a multilingual model, everything else unchanged.
4. **Result.** The hybrid search now finds the right document for 7 of 8 reworded questions (MRR 0.33 → 0.53), and ranks it first for every direct question (MRR 1.0). The multilingual embeddings alone miss 2 of 12 direct questions in the top 4; the hybrid recovers them through BM25. **Hybrid + multilingual** is the best or tied-best setup on both sets, so it became the default.

### Step 2: a larger knowledge base (7 documents, 29 questions, top-6)

Three documents were then added (engineering admission, bachelor's degrees, public engineering schools), and the test set grew to 29 questions. Same benchmark, multilingual model:

| Questions | Strategy | Hit@6 · MRR |
|---|---|---|
| Direct (18) | Embeddings only | 83% · 0.676 |
| | BM25 only | **100% · 0.972** |
| | Hybrid (RRF) | 94% · 0.815 |
| Paraphrased (11) | Embeddings only | 55% · 0.371 |
| | BM25 only | 55% · 0.424 |
| | Hybrid (RRF) | 45% · 0.336 |

The full retrieval pipeline used by the app (hybrid search, translation of non-French questions, acronym lookup) finds the expected document for **79% of the 29 questions (MRR 0.657)**.

**What it shows.** With more documents that share the same vocabulary (*informatique*, *école*, *licence*…), the plain hybrid fusion no longer wins: on reworded questions it does worse than each method alone, because each method finds different documents and RRF gives them equal weight, so neither one's best match reaches the top. The next experiments are a weighted fusion and the optional cross-encoder re-ranker (`RERANK_MODEL`), measured with the same benchmark.

**Limits.** The paraphrased set has 11 questions (about 9 points each), so the numbers are indicative. Answer quality (keyword coverage, LLM judge) is measured from the Admin dashboard; it needs enough Groq quota for 58 LLM calls, which the free tier does not always allow in one day.

Reproduce: `python -m back.eval_rag --retrieval` (it compares the current model with the other one; the app's index is not modified).

## 🔒 Security

- Passwords hashed with **PBKDF2-SHA256** (200,000 iterations, per-user salt)
- **Rate limiting** per IP, **rotating logs** (`logs/app.log`)
- Markdown output sanitized (DOMPurify on the web UI); protection against path traversal on file routes
- The API key is never logged in full, and `.env`, the database and logs are git-ignored
- Public demo mode: no state shared between visitors, admin restricted to one email, daily quota, real client IP forwarded through the proxy for rate limiting

## 🗂️ Project structure

```
infoguide/
├── back/
│   ├── backend.py        # FastAPI routes, prompts, streaming, auth, admin
│   ├── rag.py            # PDF loading, persistent Chroma index, BM25, RRF fusion
│   ├── db.py             # SQLite: users, sessions, conversations, logs, feedback, shares
│   └── eval_rag.py       # RAG evaluation (Hit@k, MRR, keyword recall, LLM judge)
├── front/
│   ├── frontend.py       # ⭐ Streamlit app (main UI)
│   ├── index.html        # Alternative web UI (served by FastAPI)
│   ├── static/           # app.css · app.js · vendor/ (marked, DOMPurify)
│   └── assets/
├── pdfs/                 # Official knowledge base (uploads/ = users' PDFs, git-ignored)
├── eval/testset.json     # Evaluation set
├── tests/                # Unit tests (pytest)
├── docs/                 # Banner & screenshots
├── deploy/               # nginx + start script (Docker) · deploy_hf.py (Hugging Face)
├── .github/workflows/    # CI: ruff + pytest
├── .streamlit/           # Streamlit theme
├── Dockerfile · docker-compose.yml · render.yaml
└── requirements.txt · .env.example · lancer.bat
```

## 🧪 Tests

29 tests cover the database layer and the whole API end to end (streaming order, auth, per-user history, admin protection, private user documents, upload validation, path traversal, rate limiting, language detection, model fallback, evaluation). The LLM, embeddings and vector store are replaced by test doubles, so the suite runs offline in about 2 seconds.

```bash
pip install pytest ruff
ruff check back front tests
pytest -q
```

## 🕓 Project history

InfoGuide was developed and tested locally over several iterations (first prototype, Streamlit interface, hybrid retrieval, evaluation, multilingual support), then published on GitHub in December 2026. The first commit is that complete version; later changes are tracked commit by commit.

## 🛣️ Roadmap

- [ ] Grow the knowledge base (admission scores, tuition, curricula per school)
- [ ] Citations highlighted inside the PDF viewer
- [ ] Evaluation dashboard over time (regression tracking)
- [x] One-command public deployment (Hugging Face Spaces)

## 👤 Author

**Balsam Khlil**, 4th-year engineering student in Data Science & AI

[![GitHub](https://img.shields.io/badge/GitHub-balsem16-181717?logo=github)](https://github.com/balsem16)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-Connect-0A66C2?logo=linkedin&logoColor=white)](https://www.linkedin.com/in/balsam-khlil-635301439/)

If you find this project useful, a ⭐ on the repository is appreciated.

## 📄 License

[MIT](LICENSE) © 2026 Balsam Khlil
