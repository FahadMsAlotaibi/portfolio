@echo off
REM ============================================================
REM  Nahdi AI CEO - one-click launcher (Windows)
REM ============================================================
cd /d "%~dp0"
title Nahdi AI CEO
echo.
echo  === Nahdi AI CEO - starting (100%% local) ===
echo.

REM ---- 1. Ollama ------------------------------------------------
set "OLLAMA_EXE=ollama"
where ollama >nul 2>nul || set "OLLAMA_EXE=%LOCALAPPDATA%\Programs\Ollama\ollama.exe"
powershell -NoProfile -Command "try { Invoke-RestMethod http://127.0.0.1:11434/api/version -TimeoutSec 2 | Out-Null; exit 0 } catch { exit 1 }"
if errorlevel 1 (
    echo  Starting Ollama server ...
    start "" /min "%OLLAMA_EXE%" serve
    ping -n 6 127.0.0.1 >nul
) else (
    echo  Ollama is already running.
)

REM ---- 2. Python environment (first run only) -------------------
if not exist ".venv\Scripts\python.exe" (
    echo  First run: creating Python virtual environment ...
    py -3.12 -m venv .venv || python -m venv .venv
    ".venv\Scripts\python.exe" -m pip install --upgrade pip
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
)

REM ---- 3. Models / data / vector store (first run only) ---------
"%OLLAMA_EXE%" list | findstr /i "qwen2.5:7b" >nul || "%OLLAMA_EXE%" pull qwen2.5:7b
"%OLLAMA_EXE%" list | findstr /i "nomic-embed-text" >nul || "%OLLAMA_EXE%" pull nomic-embed-text
if not exist "data\nahdi.db" ".venv\Scripts\python.exe" data\generate_data.py
if not exist "docs\Annual_Report_2024.pdf" ".venv\Scripts\python.exe" data\generate_docs.py
if not exist "vectorstore\chroma.sqlite3" ".venv\Scripts\python.exe" ingest.py

REM ---- 4. Launch the app ----------------------------------------
echo.
echo  Opening http://localhost:8501  (close this window to stop the app)
echo.
call ".venv\Scripts\activate.bat"
start "" /b cmd /c "ping -n 6 127.0.0.1 >nul & start http://localhost:8501"
streamlit run app.py --server.port 8501 --server.headless true
pause
