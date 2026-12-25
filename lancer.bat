@echo off
REM ==== InfoGuide : lance le backend (FastAPI) + l'interface Streamlit ====
cd /d "%~dp0"
if exist venv\Scripts\activate.bat call venv\Scripts\activate.bat
echo.
echo  [1/2] Demarrage du backend dans une nouvelle fenetre...
start "InfoGuide - Backend" cmd /k "cd /d "%~dp0" && (if exist venv\Scripts\activate.bat call venv\Scripts\activate.bat) && python -m uvicorn back.backend:app --reload"
echo  [2/2] Demarrage de l'interface Streamlit...
start "" cmd /c "timeout /t 6 /nobreak >nul & start http://localhost:8501"
python -m streamlit run front/frontend.py
pause
