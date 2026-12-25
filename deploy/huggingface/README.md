---
title: InfoGuide
emoji: 🧭
colorFrom: indigo
colorTo: purple
sdk: docker
app_port: 7860
pinned: false
license: mit
short_description: AI orientation assistant (RAG) for CS studies in Tunisia
---

# 🧭 InfoGuide

AI orientation assistant for computer engineering studies in Tunisia. It answers only from official documents and cites its sources.

- 💬 Sourced chat (French, English, Arabic, Tunisian Derja)
- 🧭 Orientation quiz → profile, specialties, schools, action plan
- ⚖️ School comparator
- 🧠 Hybrid RAG (ChromaDB + BM25, Reciprocal Rank Fusion) · FastAPI · Streamlit · Groq

**Source code:** https://github.com/balsem16/infoguide · API docs: `/api/docs`

> Public demo: conversations of visitors who are not logged in are kept only for the visit, and a daily question quota protects the API key.
