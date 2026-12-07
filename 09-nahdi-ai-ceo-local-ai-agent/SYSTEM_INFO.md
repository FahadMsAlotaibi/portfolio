# System Information

Detected on the build machine (automatically via `Get-CimInstance` and `nvidia-smi`; also shown live in the app's
🏗️ System Architecture page — `agent/sysinfo.py`).

| Component | Value |
|-----------|-------|
| CPU | AMD Ryzen 7 3700X 8-Core Processor (8 cores / 16 threads) |
| RAM | 32 GB |
| GPU | NVIDIA GeForce RTX 2080 |
| VRAM | 8 GB (8192 MiB, driver 581.08) |
| OS | Microsoft Windows 10 Home 64-bit (10.0.19045) |
| Python | 3.12.0 (project virtual env `.venv`) |
| Ollama | 0.40.21 (installed with `winget install Ollama.Ollama`) |

## Models

| Role | Model | Size | Why |
|------|-------|------|-----|
| Chat / reasoning / tool calling | `qwen2.5:7b` (Q4_K_M) | 4.7 GB | Hardware rule from the brief: GPU ≥ 8 GB VRAM **or** RAM ≥ 16 GB → `qwen2.5:7b`. This machine has both (8 GB VRAM, 32 GB RAM). The 4.7 GB model plus an 8K-token context fits entirely in the RTX 2080's VRAM, so inference runs fully on the GPU. Qwen 2.5 has reliable native tool calling in Ollama and handles English and Arabic. |
| Embeddings (RAG) | `nomic-embed-text` | 274 MB | Small, fast, 768-dim, strong retrieval quality, runs locally in Ollama. Uses the `search_document:` / `search_query:` prefixes it was trained with. |

Fallback (not needed on this machine): `qwen2.5:3b` for weaker hardware, or `llama3.2:3b` if tool calling were unreliable.
To switch models set the environment variable `NAHDI_CHAT_MODEL` (e.g. `set NAHDI_CHAT_MODEL=qwen2.5:3b`) before `run.bat`.

## Observed performance (qwen2.5:7b on the RTX 2080)

- First question after start-up: ~15–100 s (model loads into VRAM once; kept loaded for 30 min with `keep_alive`).
- Typical CEO-mode answer with 1–3 tool calls: **~4–15 s**.
- Executive Board mode (3 advisors + CEO synthesis, ~6 tool calls): **~15–30 s**.
- Indexing 8 documents (42 chunks) into ChromaDB: under a minute (first run includes loading the embedding model).

See `demo_test_results.md` for the measured response time of every demo question.
