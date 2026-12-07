# Build Notes — real problems hit during the build and how we fixed them

(Use these for the "Challenges" section of the video.)

## 1. Environment & hardware

| # | Problem | Fix |
|---|---------|-----|
| 1 | Windows reported the GPU as having **4 GB** VRAM (`Win32_VideoController.AdapterRAM` is a 32-bit field and caps at 4 GB), which would have selected the smaller 3B model. | Read VRAM from `nvidia-smi` instead → **8 GB** RTX 2080 → `qwen2.5:7b` (also justified by 32 GB RAM). `agent/sysinfo.py` uses `nvidia-smi` for the same reason. |
| 2 | The machine's default Python is **3.14**, which is very new; ChromaDB and its native dependencies may not have wheels for it. | Created the virtual env with the Python launcher: `py -3.12 -m venv .venv`. All packages installed cleanly. |
| 3 | `ollama` was installed by winget but not on the current shell's PATH. | Call it by full path (`%LOCALAPPDATA%\Programs\Ollama\ollama.exe`); `run.bat` falls back to that path automatically. |
| 4 | The first question after start-up took **~108 s** (model loading 4.7 GB into VRAM); later questions took 4–15 s. | `keep_alive="30m"` on every call so the model stays loaded. Tip for the video: ask one warm-up question before recording. |

## 2. Simulated data

| # | Problem | Fix |
|---|---------|-----|
| 5 | First data run gave **Saudization 42.9%**, already above the 40% target — the planted insight ("slightly below target") was gone. | Tuned the per-role Saudi hiring probabilities in the seeded generator → **39.8%** (just below 40%). |
| 6 | 2025 only has 11 months (Jan–Nov). The naive "2025 vs 2024" comparison showed revenue *falling* (11 months vs 12 months). | `financial_summary` compares **like-for-like Jan–Nov** and also reports the 2024 full year and a 2025 annualised run-rate. The output keys were renamed (`growth_pct_vs_jan_nov_2024`) because the model kept presenting the like-for-like growth as growth vs the full year. |
| 7 | Documents and database could disagree on numbers. | `generate_docs.py` computes the Annual Report / Board-minutes figures directly from `nahdi.db`. |

## 3. Making a small local model reliable (the biggest challenge)

| # | Problem | Fix |
|---|---------|-----|
| 8 | **"Top 5 branches by profit margin"**: the model first used `branch_performance` (ranks by profit in SAR, not margin) → wrong order. | Tool descriptions now say which tool to use for margin rankings (→ `run_sql`). |
| 9 | The model then wrote SQL with `strftime('%Y', month)`; our `month` column is text `'YYYY-MM'`, so it returned **0 rows** and the model concluded *"no branch is profitable"* — a hallucination caused by an empty result. | (a) `run_sql` automatically rewrites `strftime('%Y'/'%m'/'%Y-%m', col)` to `substr(...)`; (b) an empty result now returns a hint telling the model to fix its filter and retry. |
| 10 | Next it divided each branch's profit by **company-wide revenue** (margins of 0.6%) or by gross profit — long JOIN/CTE SQL is hard for a 7B model. | Added a **semantic-layer SQL view `branch_pnl`** (revenue, gross profit, opex, net profit, margins per branch per year). The model now writes a one-line `SELECT ... FROM branch_pnl` and gets correct margins (19.5% for Riyadh – King Fahd Road). |
| 11 | "Are we on track for digital health?" — the model searched the strategic plan but then **invented** the current online share (15.3%) and cited a tool that never returned it. | Prompt rule: "on track / meeting target" questions must also call `kpi_dashboard`; current numbers must come from data tools, documents are for policies/targets. |
| 12 | Saudization question answered with **37.9% from the 2024 Annual Report** (stale document number) instead of the live 39.8%. | `hr_analytics` description says it is the *current* source; the prompt explains that document numbers can be old. |
| 13 | The model said Saudization was "meeting the 2026 target" while showing a −0.24 gap. | `hr_analytics` now returns an explicit `saudization_status: "BELOW the 2026 target by 0.2 percentage points (NOT yet met)"`. Spelling out conclusions in tool output works better than hoping the model compares numbers. |
| 14 | Answers rarely cited sources. | Prompt asks for `[source]` citations **and** the agent appends an automatic *Sources* footer built from the tools / document pages actually used. |
| 15 | Executive Board: the CHRO confused company-wide Saudization with Abha's, the CEO's ruling was vague ("we should consider closing…"), and the CFO/CHRO mis-added per-branch numbers. | CHRO gets `scenario_simulator` (redeployment counts) and is told to check the HR policy; the close-branch simulator returns a `TOTALS` block; the CEO synthesis must choose **APPROVE / REJECT / APPROVE WITH CONDITIONS** with each heading once. |
| 16 | Decision auto-logging fired on "risks I **should** worry about" (not a decision). | Trigger changed to "should **we**", approve, reject, decide, close, open, simulate. |
| 17 | Keyword router picked the online-channel tool for "approve" (contains "app"). | Word-boundary regex `\bapp\b`. |
| 18 | Ollama's default context window can truncate 11 tool schemas + several tool results. | `num_ctx=8192` (fits in 8 GB VRAM with the 7B model) and tool outputs are trimmed to 3,500 characters; tools return compact JSON with pre-formatted numbers ("61.80M SAR"). |
| 19 | Small models sometimes skip tool calls or print the call as JSON text. | Two safety nets: a JSON-in-text tool-call parser, and a **keyword router** that selects tools when the model calls none (tested by simulating a model that skips tools — the router picked `inventory_alerts` and the answer was correct). Max 5 tool rounds; every exception becomes a readable message. |

## 4. Offline / UI

| # | Problem | Fix |
|---|---------|-----|
| 20 | ChromaDB and Streamlit both send anonymous telemetry by default (internet calls). | `Settings(anonymized_telemetry=False)` and `browser.gatherUsageStats=false`. |
| 21 | Plotly map charts download map tiles/topojson from the internet. | Used bar charts for regions instead of a map. |
| 22 | `generate_data.py` could not delete `nahdi.db` while Streamlit held it open on Windows. | Stop the app before regenerating; the app opens SQLite in read-only mode (`mode=ro`). |
| 23 | Architecture diagram was unreadably small in left-to-right layout. | Switched Graphviz to top-to-bottom layout. |
| 24 | On first launch Streamlit asks for an **e-mail address** in the console and waits — the one-click launcher hung (and crashed when there was no console). | Run Streamlit with `--server.headless true` and let `run.bat` / `run.sh` open the browser after a short delay. |
| 25 | Streamlit printed an "External URL" — it was looking up the machine's public IP on the internet. | `server.address = "localhost"` in `.streamlit/config.toml`: no external lookup, and the app is only reachable from this PC. |
| 26 | `run.bat` written with Unix line endings / the `timeout` command failed when started without a console window. | Saved with Windows CRLF line endings and used `ping -n 6 127.0.0.1` as the delay. |

## Result
After these fixes all 10 demo questions return correct, sourced answers in **4–15 s** each (Executive Board ≈ 13 s) on the
RTX 2080 — see `demo_test_results.md`.
