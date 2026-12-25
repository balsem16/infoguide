# InfoGuide : image tout-en-un (API FastAPI + interface Streamlit + nginx)
# Local :              docker compose up --build   → http://localhost:7860
# Hugging Face Space : python deploy/deploy_hf.py   (voir README)
FROM python:3.10-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 \
    HF_HOME=/app/.cache/huggingface \
    INFOGUIDE_DATA_DIR=/app/data INFOGUIDE_LOG_DIR=/app/logs \
    INFOGUIDE_API=http://127.0.0.1:8000 INFOGUIDE_PUBLIC_API=/api \
    INFOGUIDE_LOCAL=0 UPLOAD_ADMIN_ONLY=1 PORT=7860

RUN apt-get update && apt-get install -y --no-install-recommends nginx && rm -rf /var/lib/apt/lists/*
WORKDIR /app

# PyTorch CPU (beaucoup plus léger que la version GPU)
RUN pip install torch --index-url https://download.pytorch.org/whl/cpu
COPY requirements.txt .
RUN pip install -r requirements.txt

# Modèle d'embeddings téléchargé pendant le build (démarrage plus rapide)
ARG EMBED_MODEL=sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2
ENV EMBED_MODEL=${EMBED_MODEL}
RUN python -c "import os; from sentence_transformers import SentenceTransformer; SentenceTransformer(os.environ['EMBED_MODEL'])"

COPY . .
# Hugging Face lance le conteneur avec l'utilisateur 1000 : dossiers accessibles en écriture
RUN mkdir -p /app/data /app/logs /app/pdfs/uploads && chmod -R 777 /app/data /app/logs /app/pdfs /app/.cache && chmod +x deploy/start.sh

EXPOSE 7860
CMD ["bash", "deploy/start.sh"]
