# Screenshots — index

Real captures of Nahdi AI CEO running locally (Ollama `qwen2.5:7b` on an RTX 2080). App shots: Playwright headless
Chromium, 1600×900 viewport at 2× scale. Regenerate with `tools/capture_screenshots.py` and `tools/render_evidence.py`.

## Live app
| File | Caption |
|------|---------|
| `01_dashboard.png` | Executive Dashboard — KPI cards and revenue / channel charts. |
| `01b_dashboard_full.png` | Executive Dashboard, full page with every chart. |
| `02_chat_financial.png` | CEO Chat answering "Give me an executive summary of our financial performance in 2025 vs 2024." |
| `02_chat_financial_b.png` | Same answer scrolled: gross/net profit, margin, opex, basket size and key observations. |
| `03_chat_tool_calls.png` | "Tools called" inspector opened — tool name, inputs and JSON output of `financial_summary`. |
| `04_chat_region.png` | Answer to "Which region is underperforming and why? What should we do?" (Asir/Abha). |
| `04_chat_region_b.png` | Same answer scrolled: reasons, recommendations and the Decision / Rationale / Risks / Next steps block. |
| `05_chat_rag_strategy.png` | Answer to "What does our strategic plan say about digital health, and are we on track?" with citations. |
| `05_chat_rag_strategy_b.png` | Same answer scrolled: on-track check (18.73% online share vs 22% target) and decision. |
| `05_chat_rag_strategy_sources.png` | Retrieved document chunks from `Strategic_Plan_2026_2030.pdf` with source file and page. |
| `06_board_mode_advisors.png` | Executive Board mode: CFO, COO and CHRO opinions on "Should we close the loss-making branches in Abha?" |
| `07_board_mode_decision.png` | CEO final ruling — APPROVE WITH CONDITIONS with Rationale, Risks and Next steps. |
| `08_decision_lab.png` | Decision Lab: new branch in North Riyadh (rent 40,000 SAR, revenue 450,000 SAR/month) → policy verdict REJECT (payback 65.6 months). |
| `09_knowledge_base.png` | Knowledge Base: 8 indexed documents (42 chunks) and a semantic search for "Saudization target". |
| `09_knowledge_base_b.png` | Retrieved chunks for "Saudization target" with source file, page and relevance score. |
| `10_reports.png` | Reports page after generating the board report PDF. |
| `10b_board_report_page1.png` | Board report PDF, page 1 — executive summary, revenue chart, KPIs vs 2026 targets. |
| `10c_board_report_page2.png` | Board report PDF, page 2 — region/category charts, weakest branches, inventory risks, people, recent decisions. |
| `11_decision_log.png` | Decision Log — every CEO / Board decision stored in SQLite. |
| `12_architecture.png` | System Architecture page (full page): architecture diagram, hardware table and response-time statistics. |
| `12b_architecture_hardware.png` | Hardware table and response-time statistics (avg 9.8 s CEO mode, 12.5 s Board mode). |

## Build evidence (real command output)
| File | Caption |
|------|---------|
| `20_terminal_ollama_list.png` | `ollama list` — `qwen2.5:7b` (4.7 GB) and `nomic-embed-text` installed locally. |
| `21_terminal_ollama_ps.png` | `ollama ps` — both models loaded, 100% GPU, 8192-token context. |
| `22_terminal_nvidia_smi.png` | `nvidia-smi` — RTX 2080 with ~6.9 of 8 GB VRAM in use (process list filtered to Ollama). |
| `23_terminal_python_env.png` | Python 3.12 virtual environment with ollama, streamlit, chromadb, plotly, reportlab, pandas. |
| `24_project_tree.png` | Project folder structure (without .venv, caches, logs and vector-store internals). |
| `25_database_tables.png` | SQLite tables with row counts and 3 sample rows of `monthly_sales`. |
| `26_documents_indexed.png` | Files in `docs/` with sizes, and chunks per document in ChromaDB (42 total). |

## Code
| File | Caption |
|------|---------|
| `30_code_system_prompt.png` | The CEO system prompt (`agent/core.py`). |
| `31_code_tools_list.png` | Tool registry with the 11 tools and the first JSON tool schemas (`agent/tools.py`). |
| `32_code_agent_loop.png` | Agent loop: tool-calling rounds, JSON-in-text parser and keyword-router fallback (`agent/core.py`). |
| `33_code_rag.png` | RAG: page extraction, indexing into ChromaDB and semantic search (`agent/rag.py`). |
