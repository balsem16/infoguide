"""Vérifie que la clé Groq répond, modèle par modèle, et affiche l'erreur exacte sinon.

    python tools/check_groq.py

Utile quand le chat ou l'évaluation échouent : on voit tout de suite s'il s'agit d'un quota
par minute (attendre une minute), d'un quota par jour (attendre le lendemain) ou d'un modèle retiré.
"""
from dotenv import load_dotenv
from groq import Groq

load_dotenv()
client = Groq()
for model in ("openai/gpt-oss-120b", "openai/gpt-oss-20b", "qwen/qwen3.8-27b"):
    try:
        r = client.chat.completions.create(model=model, max_tokens=20,
                                           messages=[{"role": "user", "content": "Réponds juste : OK"}])
        print(f"✅ {model} : {(r.choices[0].message.content or '').strip()[:40]}")
    except Exception as e:
        print(f"❌ {model} : {str(e)[:400]}")
