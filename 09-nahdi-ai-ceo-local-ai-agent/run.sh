#!/usr/bin/env bash
# Nahdi AI CEO - one-command launcher (macOS / Linux)
set -e
cd "$(dirname "$0")"
echo "=== Nahdi AI CEO - starting (100% local) ==="

if ! curl -s http://127.0.0.1:11434/api/version >/dev/null 2>&1; then
  echo "Starting Ollama server ..."
  (ollama serve >/dev/null 2>&1 &)
  sleep 5
fi

if [ ! -x ".venv/bin/python" ]; then
  echo "First run: creating Python virtual environment ..."
  python3 -m venv .venv
  .venv/bin/python -m pip install --upgrade pip
  .venv/bin/python -m pip install -r requirements.txt
fi

ollama list | grep -q "qwen2.5:7b" || ollama pull qwen2.5:7b
ollama list | grep -q "nomic-embed-text" || ollama pull nomic-embed-text
[ -f data/nahdi.db ] || .venv/bin/python data/generate_data.py
[ -f docs/Annual_Report_2024.pdf ] || .venv/bin/python data/generate_docs.py
[ -f vectorstore/chroma.sqlite3 ] || .venv/bin/python ingest.py

source .venv/bin/activate
( sleep 5; (xdg-open http://localhost:8501 || open http://localhost:8501) >/dev/null 2>&1 ) &
streamlit run app.py --server.port 8501 --server.headless true
