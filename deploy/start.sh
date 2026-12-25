#!/usr/bin/env bash
# Démarre l'API, l'interface et le reverse proxy dans un seul conteneur.
set -e
PORT="${PORT:-7860}"
cd /app

echo "🚀 API FastAPI…"
uvicorn back.backend:app --host 127.0.0.1 --port 8000 &

echo "🎈 Interface Streamlit…"
streamlit run front/frontend.py --server.port 8501 --server.address 127.0.0.1 \
  --server.headless true --browser.gatherUsageStats false \
  --server.enableXsrfProtection false --server.enableCORS false &

echo "🌐 nginx sur le port ${PORT}"
sed "s/__PORT__/${PORT}/" /app/deploy/nginx.conf > /tmp/nginx.conf
exec nginx -e /dev/stderr -c /tmp/nginx.conf -g 'daemon off;'
