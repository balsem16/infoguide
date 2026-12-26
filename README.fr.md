<div align="center"><img src="docs/banner.jpg" alt="InfoGuide" width="100%"></div>

# 🧭 InfoGuide : ta boussole en informatique

> 🇬🇧 [English version](README.md)

Chatbot **RAG** d'orientation pour les études d'ingénierie informatique en Tunisie.
Stack : **FastAPI · LangChain · Chroma · Sentence-Transformers · Groq (GPT-OSS / Qwen vision / Whisper) · Streamlit**, plus une interface web alternative en HTML/CSS/JS.

---

## ▶️ Lancer le projet

### Option 1 : double-clic
Double-clique sur **`lancer.bat`**. Il ouvre le backend dans une fenêtre, lance Streamlit, puis ouvre le navigateur.

### Option 2 : deux terminaux VS Code (venv activé)
```powershell
# Terminal 1 : le backend (API + IA)
uvicorn back.backend:app --reload

# Terminal 2 : l'interface Streamlit
streamlit run front/frontend.py
```

| Lien | Contenu |
|---|---|
| http://localhost:8501 | **Interface Streamlit** (principale) |
| http://127.0.0.1:8000 | Interface web HTML/JS (alternative, servie par FastAPI) |
| http://127.0.0.1:8000/docs | Documentation interactive de l'API (Swagger) |

> 💡 Le **premier compte créé** devient **administrateur** et a accès à l'onglet Admin.

### 🤖 Modèle IA
Groq a retiré `llama-3.1-8b-instant` en 2026. Au démarrage, le backend choisit donc **automatiquement** le premier modèle disponible sur ton compte, dans cet ordre : `openai/gpt-oss-120b`, `openai/gpt-oss-20b`, `qwen/qwen3-32b`… Si le grand modèle atteint son quota en cours de route, la réponse bascule aussitôt sur le petit. Le modèle utilisé s'affiche dans le terminal et dans la barre latérale. Pour en imposer un, ajoute `GROQ_MODEL=...` dans `.env`.

---

## ✨ Fonctionnalités

### 💬 Chat
- **Dictée vocale** 🎤 dans Streamlit : transcription avec Whisper (Groq)
- Réponses en **streaming** (mot par mot), avec un bouton ⏹️ pour arrêter
- Les fichiers de la base officielle restent cachés ; quand une réponse s'appuie sur **tes propres PDF**, le fichier, la page et les **extraits exacts** sont affichés
- **Réglages** : nombre d'extraits consultés, questions de suivi activées ou non
- **Questions de suivi** générées automatiquement après chaque réponse
- **Mémoire** de la conversation : les questions courtes comme « et à l'étranger ? » sont comprises
- **4 langues** détectées automatiquement : Français, English, العربية, **Derja tunisienne** 🇹🇳 (en lettres latines). La question est traduite en français pour la recherche, la réponse revient dans la langue de l'utilisateur
- **Vision** 🖼️ : joins une image (relevé de notes, emploi du temps…) ou colle-la avec Ctrl+V
- Dictée vocale 🎤, lecture à voix haute 🔊, copier, régénérer, modifier une question, 👍 / 👎
- Export **PDF** et **Markdown**, **lien de partage** en lecture seule

### 🗂️ Historique (panneau de gauche)
- Discussions classées par date : Épinglées, Aujourd'hui, Hier, 7 jours, 30 jours, Plus ancien
- Recherche dans les titres et le contenu, épingler, renommer, supprimer
- **Mode invité** : l'historique reste dans le navigateur
- **Connecté** : l'historique est sauvegardé en base SQLite et synchronisé. Les discussions faites en invité sont importées dans le compte

### 🧭 Quiz d'orientation
7 questions, puis l'IA génère un profil : spécialités avec score, établissements conseillés, métiers, compétences à développer et plan d'action. Le profil se télécharge en rapport imprimable.

### ℹ️ À propos
Page qui explique le pipeline RAG étape par étape, avec le schéma d'architecture, les stats en direct et les technologies.

### ⚖️ Comparateur
Cartes d'établissements (public/privé, adresse, spécialités) extraites des PDF, avec filtres. Choisis 2 à 4 établissements (extraits automatiquement des PDF, ou ajoutés à la main). Tu obtiens un tableau comparatif suivi d'un conseil.

### 📂 Mes documents
Chaque utilisateur ajoute ses propres PDF (cours, brochure d'école…) : ils sont indexés à chaud et servent aussi pour les réponses. La page n'affiche que les documents de l'utilisateur, qu'il peut supprimer ; la base officielle reste cachée.

### 📊 Tableau de bord (admin)
KPIs, courbe des questions sur 14 jours, répartition des langues, fonctionnalités utilisées, documents les plus cités, questions fréquentes, satisfaction, et **évaluation du RAG** en un clic.

---

## 🧠 Pipeline RAG

```
PDF ─► PyPDFLoader ─► RecursiveCharacterTextSplitter (800 / 120)
                              │
           ┌──────────────────┴──────────────────┐
  Embeddings multilingues                 BM25 (mots-clés)
  + Chroma (persistante)                         │
           └──────────────────┬──────────────────┘
     Fusion RRF (+ re-ranking cross-encoder optionnel)
                              │
    Prompt (contexte + historique + langue) ─► Groq
                              │
  Streaming NDJSON : sources → tokens → questions de suivi
```

- **Chroma persistante** (`data/chroma`) : les embeddings ne sont recalculés que si un PDF change
- **Recherche hybride** : sémantique + BM25, fusionnées par *Reciprocal Rank Fusion*
- **Re-ranking** optionnel : `RERANK_MODEL=cross-encoder/mmarco-mMiniLMv2-L12-H384-v1` dans `.env`

### 📏 Évaluation
Le jeu de test se trouve dans `eval/testset.json` : 29 questions, dont 18 reprennent les mots des documents et 11 sont reformulées. Métriques mesurées :

| Métrique | Signification |
|---|---|
| **Hit@k** | la bonne source est-elle dans les k extraits retrouvés ? |
| **MRR** | à quel rang arrive-t-elle ? |
| **Couverture mots-clés** | les éléments attendus sont-ils dans la réponse ? |
| **Note du juge** | un LLM note la réponse de 1 à 5 |
| **Latence** | temps de réponse moyen |

Pour lancer l'évaluation : depuis le tableau de bord, ou en ligne de commande :
```bash
python -m back.eval_rag --retrieval   # recherche seule, sans LLM (quelques secondes)
python -m back.eval_rag               # évaluation complète avec le juge LLM
```
La première commande compare **embeddings seuls**, **BM25 seul** et **hybride RRF** sur les mêmes questions (Hit@k, MRR, latence).

**Étape 1 : choix du modèle d'embeddings (4 documents, 20 questions, top-4)**

| Questions | Stratégie | Modèle anglais<br>Hit@4 · MRR | **Modèle multilingue**<br>Hit@4 · MRR |
|---|---|---|---|
| Directes (12) | Embeddings seuls | 100 % · 0,708 | 83 % · 0,771 |
| | BM25 seul | 100 % · 1,000 | 100 % · 1,000 |
| | **Hybride (RRF)** | 100 % · 0,958 | **100 % · 1,000** |
| Reformulées (8) | Embeddings seuls | 50 % · 0,260 | 88 % · 0,531 |
| | BM25 seul | 38 % · 0,375 | 38 % · 0,375 |
| | **Hybride (RRF)** | 62 % · 0,333 | **88 % · 0,531** |

1. **Constat** : avec le modèle anglais `all-MiniLM-L6-v2`, toutes les stratégies étaient faibles sur les questions reformulées (5/8 au mieux).
2. **Hypothèse** : le modèle d'embeddings est anglais, alors que les questions et les PDF sont en français.
3. **Test** : passage au modèle multilingue `paraphrase-multilingual-MiniLM-L12-v2`, sans rien changer d'autre.
4. **Résultat** : l'hybride retrouve le bon document pour 7 questions reformulées sur 8 (MRR 0,33 → 0,53) et le classe premier pour toutes les questions directes (MRR 1,0). Les embeddings multilingues seuls ratent 2 questions directes sur 12 ; l'hybride les rattrape grâce à BM25. **Hybride + multilingue** est la meilleure configuration (ou à égalité) sur les deux jeux : c'est le nouveau réglage par défaut.

**Étape 2 : une base plus grande (7 documents, 29 questions, top-6)**

Trois documents ont ensuite été ajoutés (accès aux écoles d'ingénieurs, licence LMD, écoles publiques) et le jeu de test est passé à 29 questions. Même mesure, modèle multilingue :

| Questions | Stratégie | Hit@6 · MRR |
|---|---|---|
| Directes (18) | Embeddings seuls | 83 % · 0,676 |
| | BM25 seul | **100 % · 0,972** |
| | Hybride (RRF) | 94 % · 0,815 |
| Reformulées (11) | Embeddings seuls | 55 % · 0,371 |
| | BM25 seul | 55 % · 0,424 |
| | Hybride (RRF) | 45 % · 0,336 |

La recherche complète de l'application (hybride, traduction des questions en derja/arabe/anglais, recherche des sigles) retrouve le bon document pour **79 % des 29 questions (MRR 0,657)**.

**Ce que ça montre** : avec plus de documents qui partagent le même vocabulaire (*informatique*, *école*, *licence*…), la fusion hybride simple ne gagne plus. Sur les questions reformulées, elle fait moins bien que chaque méthode seule : les deux méthodes trouvent des documents différents et RRF leur donne le même poids, si bien que le meilleur résultat de chacune ne remonte pas en tête. Prochaines expériences : une fusion pondérée et le re-classement par cross-encoder (variable `RERANK_MODEL`, déjà prévue), mesurés avec le même banc d'essai.

**Limites** : 11 questions reformulées (environ 9 points chacune) : les chiffres sont indicatifs. La qualité des réponses (mots-clés, juge LLM) se mesure depuis le tableau de bord ; il faut assez de quota Groq pour 58 appels, ce que l'offre gratuite ne permet pas toujours en une journée.

Pour reproduire : `python -m back.eval_rag --retrieval` (compare le modèle actuel avec l'autre, sans toucher à l'index de l'application).

---

## 🔐 Sécurité & robustesse
- Mots de passe hachés (**PBKDF2-SHA256**, 200 000 itérations, avec sel) et jetons de session
- **Rate limiting** : 20 requêtes IA par minute et par IP (`RATE_LIMIT`)
- **Logs** dans `logs/app.log` (rotation automatique) et journal des questions en base
- Rendu Markdown nettoyé (DOMPurify), protection contre le *path traversal* sur les fichiers
- La clé API n'est jamais affichée en entier

---

## 🗂️ Structure
```
infoguide/
├── back/
│   ├── backend.py     # API FastAPI (routes)
│   ├── rag.py         # index persistant + recherche hybride
│   ├── db.py          # SQLite : users, conversations, logs, feedback, partages
│   └── eval_rag.py    # évaluation du RAG
├── front/
│   ├── index.html
│   ├── frontend.py    # ⭐ interface Streamlit (principale)
│   ├── index.html + static/   # interface web alternative
│   └── assets/        # hero.png (illustration originale), orb.png
├── .streamlit/config.toml     # thème Streamlit
├── pdfs/              # base de connaissances
├── eval/testset.json
├── tests/                     # tests unitaires (pytest)
├── docs/                      # bannière + captures d'écran
├── .github/workflows/ci.yml   # intégration continue (ruff + pytest)
├── data/              # (généré) infoguide.db + chroma/
├── logs/              # (généré)
├── Dockerfile · docker-compose.yml · render.yaml
├── requirements.txt · .env.example · lancer.bat
```

---

## 🐳 Docker
Une seule image lance tout : nginx sert Streamlit sur `/` et l'API sur `/api`.
```bash
docker compose up --build
```
Puis ouvre http://localhost:7860 (docs de l'API : http://localhost:7860/api/docs).

## 🌍 Déploiement en ligne

### 🤗 Hugging Face Spaces (gratuit) : une commande
```bash
pip install huggingface_hub
python deploy/deploy_hf.py --admin-email ton.email@exemple.com
```
1. Crée un compte sur https://huggingface.co et un token **Write** (Settings → Access Tokens).
2. Lance la commande : elle demande le token, crée le Space, enregistre `GROQ_API_KEY` (lue dans `.env`) comme **secret**, envoie le code et affiche le lien public.
3. Attends la fin du build (5 à 10 min la première fois), puis crée un compte sur la démo avec l'email admin.

Relance la même commande pour mettre la démo à jour. En mode démo : l'historique des invités reste dans leur session, seul `ADMIN_EMAIL` est admin et peut ajouter des PDF, et un quota journalier (`DAILY_LIMIT`, 300 par défaut) protège ta clé Groq.

### Render
`render.yaml` est fourni : New + → Blueprint, puis renseigne `GROQ_API_KEY` et `ADMIN_EMAIL`.

---

## 🕓 Historique du projet

InfoGuide a été développé et testé en local en plusieurs étapes (premier prototype, interface Streamlit, recherche hybride, évaluation, multilinguisme), puis publié sur GitHub en décembre 2026. Le premier commit correspond à cette version complète ; les changements suivants sont suivis commit par commit.

## 👤 Auteur
**Balsam Khlil**, 4e année du cycle ingénieur Data Science & IA · [GitHub](https://github.com/balsem16)

Licence [MIT](LICENSE).
