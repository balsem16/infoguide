"""
Publie InfoGuide sur Hugging Face Spaces (Docker) en une seule commande.

Avant la 1re fois :
  1. Crée un compte gratuit sur https://huggingface.co
  2. Crée un token avec le droit « Write » : https://huggingface.co/settings/tokens

Puis, depuis le dossier du projet (venv activé) :
  python deploy/deploy_hf.py --admin-email ton.email@exemple.com

Le script :
  • crée (ou met à jour) le Space  <ton-pseudo>/infoguide
  • y enregistre ta clé GROQ_API_KEY (lue dans .env) comme *secret* : elle n'est jamais publiée
  • envoie le code, les PDF et la configuration Docker
  • affiche le lien public de la démo
Relance-le après chaque modification pour mettre la démo à jour.
"""
import argparse
import getpass
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

IGNORE = [
    "venv/*", ".venv/*", "data/*", "logs/*", "pdfs/uploads/*", ".env", ".git/*", ".github/*", ".vscode/*",
    "*__pycache__*", "*.pyc", "*desktop.ini", "*_old.py", ".pytest_cache/*", ".ruff_cache/*",
    "docs/*", "tests/*", "README.md", "README.fr.md", "deploy/deploy_hf.py",
]


def read_env_key(name):
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            if line.strip().startswith(name + "="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    return os.getenv(name)


def main():
    p = argparse.ArgumentParser(description="Déploie InfoGuide sur Hugging Face Spaces")
    p.add_argument("--space", default="infoguide", help="nom du Space (défaut : infoguide)")
    p.add_argument("--admin-email", help="email du compte qui aura accès à l'onglet Admin")
    p.add_argument("--daily-limit", type=int, default=300, help="questions max par jour (protège ta clé Groq)")
    p.add_argument("--token", help="token Hugging Face (sinon HF_TOKEN ou saisie masquée)")
    args = p.parse_args()

    try:
        from huggingface_hub import HfApi
    except ImportError:
        sys.exit("❌ Installe d'abord : pip install huggingface_hub")

    groq_key = read_env_key("GROQ_API_KEY")
    if not groq_key:
        sys.exit("❌ GROQ_API_KEY introuvable dans .env")

    token = args.token or os.getenv("HF_TOKEN") or getpass.getpass("🔑 Token Hugging Face (Write) : ").strip()
    api = HfApi(token=token)
    user = api.whoami()["name"]
    repo_id = f"{user}/{args.space}"
    print(f"👤 Connecté à Hugging Face : {user}")

    api.create_repo(repo_id, repo_type="space", space_sdk="docker", exist_ok=True)
    print(f"📦 Space : https://huggingface.co/spaces/{repo_id}")

    api.add_space_secret(repo_id, "GROQ_API_KEY", groq_key)
    api.add_space_variable(repo_id, "DAILY_LIMIT", str(args.daily_limit))
    if args.admin_email:
        api.add_space_variable(repo_id, "ADMIN_EMAIL", args.admin_email.strip().lower())
    print("🔐 Clé Groq enregistrée comme secret · quota :", args.daily_limit, "questions / jour")

    print("⬆️  Envoi du projet (1 à 2 minutes la première fois)…")
    api.upload_folder(folder_path=str(ROOT), repo_id=repo_id, repo_type="space",
                      ignore_patterns=IGNORE, commit_message="Mise à jour de la démo InfoGuide")
    api.upload_file(path_or_fileobj=str(ROOT / "deploy" / "huggingface" / "README.md"), path_in_repo="README.md",
                    repo_id=repo_id, repo_type="space", commit_message="README du Space")

    app_url = f"https://{user.lower()}-{args.space.lower()}.hf.space"
    print("\n✅ Envoyé ! Hugging Face construit l'image (≈ 5 à 10 min la première fois).")
    print(f"   Suivi du build : https://huggingface.co/spaces/{repo_id}?logs=build")
    print(f"   Démo publique  : {app_url}")
    if args.admin_email:
        print(f"   Admin          : crée un compte sur la démo avec {args.admin_email}")


if __name__ == "__main__":
    main()
