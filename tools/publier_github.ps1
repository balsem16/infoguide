# Publie InfoGuide sur GitHub (dépôt balsem16/infoguide).
# Lancer depuis le dossier du projet :
#     powershell -ExecutionPolicy Bypass -File tools\publier_github.ps1
#
# 1. Crée le dépôt git local et le premier commit (si ce n'est pas déjà fait).
# 2. Vérifie qu'aucun fichier secret (.env, data/, logs/, venv/) n'est inclus.
# 3. Envoie le code sur https://github.com/balsem16/infoguide
#    (le dépôt doit exister sur GitHub, vide, sans README).

$ErrorActionPreference = "Stop"
$Repo = "https://github.com/balsem16/infoguide.git"

function Stop-WithMessage($msg) {
    Write-Host ""
    Write-Host "❌ $msg" -ForegroundColor Red
    exit 1
}

if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    Stop-WithMessage "Git n'est pas installé. Installe-le depuis https://git-scm.com, rouvre VS Code et relance ce script."
}

# Identité git (nom et e-mail affichés dans les commits)
if (-not (git config user.name)) {
    git config --global user.name "Balsam Khlil"
}
if (-not (git config user.email)) {
    $mail = Read-Host "Ton e-mail GitHub (pour signer les commits)"
    git config --global user.email $mail
}

if (-not (Test-Path ".git")) {
    Write-Host "→ Création du dépôt git local" -ForegroundColor Cyan
    git init | Out-Null
    git branch -M main
}

git add .

# Garde-fou : aucun secret ne doit partir sur GitHub
$staged = git diff --cached --name-only
$danger = $staged | Where-Object { $_ -match '(^|/)\.env$' -or $_ -match '^(data|logs|venv|\.venv)/' -or $_ -match '^pdfs/uploads/' }
if ($danger) {
    git reset | Out-Null
    Stop-WithMessage "Fichiers sensibles détectés, rien n'a été envoyé :`n$($danger -join "`n")"
}

Write-Host ""
Write-Host "Fichiers qui vont être publiés ($(@($staged).Count)) :" -ForegroundColor Cyan
$staged | ForEach-Object { Write-Host "   $_" }
Write-Host ""
Write-Host "✅ Aucun secret dans la liste (.env, data/, logs/, venv/ sont exclus)." -ForegroundColor Green
$ok = Read-Host "Publier sur GitHub ? (o/n)"
if ($ok -ne "o") {
    git reset | Out-Null
    Write-Host "Annulé, rien n'a été envoyé."
    exit 0
}

if ($staged) {
    git rev-parse --verify HEAD 2>$null | Out-Null
    if ($LASTEXITCODE -eq 0) {
        $msg = Read-Host "Message du commit (Entrée = « Mise à jour »)"
        if (-not $msg) { $msg = "Mise à jour" }
    } else {
        $msg = "InfoGuide 3.1 : assistant d'orientation RAG (FastAPI, Streamlit, Groq)"
    }
    git commit -m $msg | Out-Null
}

if (-not (git remote | Select-String -Quiet "origin")) {
    git remote add origin $Repo
}

Write-Host "→ Envoi sur $Repo (une fenêtre de connexion GitHub peut s'ouvrir)" -ForegroundColor Cyan
git push -u origin main
if ($LASTEXITCODE -ne 0) {
    Stop-WithMessage "L'envoi a échoué. Vérifie que le dépôt https://github.com/balsem16/infoguide existe et qu'il est vide, puis relance."
}
Write-Host ""
Write-Host "🎉 Publié : https://github.com/balsem16/infoguide" -ForegroundColor Green
