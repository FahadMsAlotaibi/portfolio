# 💊 Nahdi AI CEO — Local AI CEO Agent

A fully local "AI CEO" for **Nahdi Medical Company** (Saudi pharmacy & healthcare retail chain). It answers executive
questions from company data and documents, runs what-if scenarios, consults an AI Executive Board (CFO, COO, CHRO),
writes board reports and logs decisions — **100% offline after setup**, no cloud APIs.

> ⚠️ **Disclaimer:** Simulated dataset inspired by Nahdi's public business profile, for academic purposes only — not
> official company figures.

![Executive Dashboard](docs/screenshots/01_dashboard.png)

## ✨ Features
- **CEO Chat** — ask in plain English (or Arabic); the agent calls real tools on the company database and documents and
  answers with cited sources. A "Tools called" inspector shows every tool, its inputs and outputs.
- **Executive Board mode** — CFO, COO and CHRO advisor agents give their positions, then the CEO issues a ruling
  (APPROVE / REJECT / APPROVE WITH CONDITIONS) that is logged automatically.
- **Executive Dashboard** — KPI cards and interactive Plotly charts.
- **Decision Lab** — what-if simulator (new branch, close branch, price change, marketing budget) with policy checks.
- **Knowledge Base (RAG)** — 7 PDFs + an Excel budget indexed in ChromaDB; upload new documents and test semantic search.
- **Board Reports** — one-click PDF executive report with charts.
- **Decision Log** — every decision recorded in SQLite.
- **System Architecture** — live diagram, hardware and response-time statistics.

## 🧱 Tech stack
Python 3.12 · Ollama (`qwen2.5:7b`, `nomic-embed-text`) · ChromaDB · SQLite · Streamlit · Plotly · reportlab ·
matplotlib · pandas · pypdf — no LangChain, no cloud APIs.

## 💻 Hardware (development & test machine)
AMD Ryzen 7 3700X (8 cores / 16 threads) · 32 GB RAM · NVIDIA GeForce RTX 2080 (8 GB VRAM) · Windows 10 Home.
`qwen2.5:7b` (Q4, ~4.7 GB) runs 100% on the GPU; typical answers take 4–15 s (Executive Board ≈ 13 s).
See `SYSTEM_INFO.md` for details.

---

## ▶️ How to run

**Windows:** double-click **`run.bat`** (or run `.\run.bat` in a terminal).
**macOS / Linux:** `./run.sh`

The script starts Ollama if needed, (first run only) creates the virtual environment, pulls the models, generates the
data/documents and builds the vector store, then opens the app at **http://localhost:8501**.

Manual equivalent:
```powershell
.\.venv\Scripts\activate
streamlit run app.py
```

Rebuild everything from scratch (all steps are seeded and re-runnable):
```powershell
.\.venv\Scripts\python.exe data\generate_data.py     # SQLite database
.\.venv\Scripts\python.exe data\generate_docs.py     # 7 PDFs + Budget_2026.xlsx
.\.venv\Scripts\python.exe ingest.py                 # ChromaDB index
.\.venv\Scripts\python.exe tests\run_demo_questions.py   # re-test the 10 demo questions
```

## 🏗️ Architecture

```
User ──► Streamlit UI (app.py) ──► CEO Agent (agent/core.py, Ollama qwen2.5:7b, native tool calling)
                                     │   └─ Executive Board mode: CFO · COO · CHRO advisor agents → CEO synthesis
                                     ▼
                               11 tools (agent/tools.py)
                     ┌───────────────┼────────────────┬──────────────────┐
               SQLite data/nahdi.db  ChromaDB vectorstore/   Report generator    decision_log
               (sales, expenses, HR,  (nomic-embed-text,     (reportlab +         (SQLite)
                inventory, KPIs)       docs/*.pdf, *.xlsx)    matplotlib → reports/)
```

| Layer | Technology |
|-------|-----------|
| LLM runtime | Ollama (local), `qwen2.5:7b` chat model, `nomic-embed-text` embeddings |
| Agent | Plain Python + `ollama` package native tool calling (no LangChain) |
| Structured data | SQLite (`data/nahdi.db`) |
| Unstructured data (RAG) | ChromaDB persistent store, 800-char chunks with 150 overlap, source + page metadata |
| UI | Streamlit + Plotly, green/white theme |
| Reports | reportlab + matplotlib |

### Robustness for a small local model
- Max **5 tool-call rounds** per question.
- If the model makes no tool call (or prints a malformed one), a **keyword router** picks the right tools and the model
  answers from their results. Malformed JSON tool calls in text are parsed and executed.
- Every tool and model call is wrapped in try/except → the UI never crashes.
- Tools are high-level and return compact JSON; `run_sql` is read-only (SELECT/WITH only, read-only SQLite connection,
  forbidden keywords rejected).
- Automatic "Sources" footer built from the tools/documents actually used.

## 🧰 Tools

| # | Tool | What it does |
|---|------|--------------|
| 1 | `financial_summary(year)` | Revenue, gross profit, margin, opex, net profit, like-for-like YoY growth |
| 2 | `branch_performance(region, year, top_n, worst)` | Branch ranking by net profit, region summary, loss-making branches |
| 3 | `category_channel_analysis(year)` | Category margins/growth, Online App vs Store |
| 4 | `kpi_dashboard(months)` | KPI trends vs 2026 strategic targets |
| 5 | `hr_analytics(city)` | Headcount, Saudization, turnover (by city), payroll |
| 6 | `inventory_alerts(days)` | Near-expiry stock value at risk, items below reorder level |
| 7 | `search_company_documents(query)` | RAG over PDFs + Excel with source file and page |
| 8 | `run_sql(query)` | Read-only SQL with the schema in its description |
| 9 | `scenario_simulator(type, params)` | New branch (payback + policy verdict), close branch, price change, marketing change |
| 10 | `generate_board_report()` | PDF executive report with charts in `reports/` |
| 11 | `log_decision(question, decision, rationale)` | Writes to `decision_log` |

**Executive Board mode:** the CFO (finance + scenario tools), COO (branches, inventory, KPIs) and CHRO (HR, policies)
agents each call their own tools and give a short opinion (Position: SUPPORT / OPPOSE / CONDITIONAL); the CEO then
synthesizes a final ruling (Decision / Rationale / Risks / Next steps) and logs it.

## 🖥️ App pages
1. **CEO Chat** — streaming answers, tool-call inspector, Executive Board toggle, response time per answer, memory within the session.
2. **Executive Dashboard** — KPI cards and Plotly charts (revenue trend, online vs store, regions, category margins, Saudization vs target, OTC seasonality).
3. **Decision Lab** — scenario forms (new branch / close branch / price / marketing) + "Ask the Board".
4. **Knowledge Base** — indexed documents, upload & index a new PDF/Excel live, test semantic search.
5. **Reports** — generate and download the board PDF.
6. **Decision Log** — all logged decisions.
7. **System Architecture** — diagram, hardware, response-time statistics.

## 📁 Project structure
```
app.py                  Streamlit UI
config.py               paths, model names, as-of date
ingest.py               (re)index docs/ into ChromaDB
agent/core.py           CEO agent, router fallback, Executive Board
agent/tools.py          the 11 tools + JSON schemas
agent/rag.py            chunking, embeddings, ChromaDB search
agent/report.py         board report PDF
agent/db.py             SQLite helpers + schema text
agent/sysinfo.py        hardware detection
data/generate_data.py   seeded simulated database → data/nahdi.db
data/generate_docs.py   7 PDFs + Budget_2026.xlsx → docs/
tests/run_demo_questions.py  runs the 10 demo questions → demo_test_results.md
tools/capture_screenshots.py real app screenshots (Playwright) → docs/screenshots/
tools/render_evidence.py     terminal + code images → docs/screenshots/
run.bat / run.sh        one-click launchers
```

## 📊 Simulated data (seeded, reproducible)
35 branches in 6 regions · Jan 2023 – Nov 2025 monthly sales by category & channel · expenses · 373 employee records
(332 active) · 770 inventory lines · monthly KPIs · 2026 strategic targets · decision log.
Planted insights: Online App +~35% YoY vs stores +~5%; Beauty & Personal Care highest margin (46%); Asir/Abha
loss-making with 2 Abha branches negative in 2025; Jeddah pharmacist turnover ~60%; ~39 inventory lines expiring within
60 days; Saudization 39.8% vs 40% target; Ramadan peaks and winter OTC cold & flu spike.
"Today" for the agent is **30 Nov 2025** (the last data month).

## 📸 Screenshots
All screenshots are real captures of the app running locally with `qwen2.5:7b` — full list in
[`docs/screenshots/INDEX.md`](docs/screenshots/INDEX.md).

| | |
|---|---|
| **Executive Dashboard**<br>![Dashboard](docs/screenshots/01_dashboard.png) | **CEO Chat — financial summary**<br>![Chat](docs/screenshots/02_chat_financial.png) |
| **Tool calls inspector**<br>![Tool calls](docs/screenshots/03_chat_tool_calls.png) | **Executive Board: CFO · COO · CHRO**<br>![Board advisors](docs/screenshots/06_board_mode_advisors.png) |
| **CEO final decision**<br>![Board decision](docs/screenshots/07_board_mode_decision.png) | **Decision Lab — new branch in North Riyadh**<br>![Decision Lab](docs/screenshots/08_decision_lab.png) |
| **Knowledge Base (RAG)**<br>![Knowledge base](docs/screenshots/09_knowledge_base.png) | **Generated board report (PDF)**<br>![Board report](docs/screenshots/10b_board_report_page1.png) |

**System Architecture**

![Architecture](docs/screenshots/12_architecture.png)

The screenshots can be regenerated with `tools/capture_screenshots.py` (Playwright, app running on port 8501) and
`tools/render_evidence.py` (terminal and code images).

## 🔒 Privacy / offline
No internet calls from the app: Ollama runs on `localhost`, ChromaDB telemetry is disabled, Streamlit usage stats are
disabled (`.streamlit/config.toml`), and charts are drawn locally (no online map tiles).

See also: `SYSTEM_INFO.md`, `BUILD_NOTES.md`, `DEMO_QUESTIONS.md`, `demo_test_results.md`.

## 🎓 Context
University course project — **MIS431 Selected Topics in MIS** (team project, 5 members).

> ⚠️ Simulated dataset inspired by Nahdi's public business profile, for academic purposes only — not official company
> figures. Not affiliated with or endorsed by Nahdi Medical Company.
