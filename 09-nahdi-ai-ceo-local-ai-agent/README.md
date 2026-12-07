# Nahdi AI CEO — Local AI Agent

**Type:** Team project (5 members) · **Course:** MIS431 Selected Topics in MIS · **Date:** December 2026
**Tools:** Python, Ollama (Qwen 2.5 7B, nomic-embed-text), ChromaDB, SQLite, Streamlit, Plotly, ReportLab

![Executive Dashboard](docs/screenshots/01_dashboard.png)

## The problem
Build an AI agent that acts as the CEO of a real company and supports financial analysis, strategy, operations, reporting and decision making. It has to run **100% locally on one computer**, with no internet and no paid APIs, so company data never leaves the device.

We chose **Nahdi Medical Company**, a Saudi pharmacy chain with many branches and a fast-growing online app.

## What we built
1. **A local language model**: Qwen 2.5 7B running in Ollama, fully on the GPU.
2. **A company database**: SQLite with 35 branches, monthly sales for 2023–2025, 373 employees, inventory and KPIs.
3. **Document search (RAG)**: 7 company PDFs and a 2026 budget in Excel, split into 42 chunks and stored in ChromaDB. Answers cite the file and page.
4. **A tool-calling agent**: 11 tools, including financial summary, branch performance, KPI dashboard, HR analytics, inventory alerts, read-only SQL, a scenario simulator and a board-report generator.
5. **An Executive Board mode**: three advisor agents (CFO, COO, CHRO) give their opinions, then the CEO agent makes the final decision and logs it.
6. **A Streamlit app**: chat, executive dashboard, decision lab, knowledge base, PDF reports, decision log and a live architecture page.

## Results
| Measure | Result |
|---|---|
| Demo questions answered correctly | 10 of 10 |
| Typical answer time | 4–15 seconds |
| Executive Board decision (3 advisors + CEO) | about 13 seconds |
| Internet needed after setup | None |

**Hardware:** AMD Ryzen 7 3700X · 32 GB RAM · NVIDIA RTX 2080 (8 GB) · Windows 10

## Main challenges
| Problem | Solution |
|---|---|
| The model wrote wrong SQL, got an empty result, and concluded no branch was profitable | Added a ready SQL view with each branch's profit, so queries became one simple line |
| The model sometimes used old numbers from documents or misread a target | Tools now return the conclusion in plain words, for example "below target by 0.2 points" |
| Small models sometimes skip tool calls | Added a keyword router as a fallback that picks the right tool |
| First answer took about 100 seconds | Kept the model loaded in GPU memory for 30 minutes |

All 26 problems and fixes are in [`BUILD_NOTES.md`](BUILD_NOTES.md).

## Screenshots
| | |
|---|---|
| **CEO chat with tool calls**<br><img src="docs/screenshots/03_chat_tool_calls.png" width="420"> | **Executive Board opinions**<br><img src="docs/screenshots/06_board_mode_advisors.png" width="420"> |
| **Decision Lab: new branch simulation**<br><img src="docs/screenshots/08_decision_lab.png" width="420"> | **Knowledge base (RAG)**<br><img src="docs/screenshots/09_knowledge_base.png" width="420"> |

<img src="docs/screenshots/12_architecture.png" width="600">

All screenshots are in [`docs/screenshots`](docs/screenshots).

## Files
- [`TECHNICAL_README.md`](TECHNICAL_README.md): architecture, setup and how to run
- [`agent/`](agent): the agent, tools, RAG and report generator
- [`app.py`](app.py): the Streamlit app
- [`data/`](data): data generator and the SQLite database
- [`demo_test_results.md`](demo_test_results.md): the 10 test questions with full answers and timings

**Data note:** the dataset is simulated, inspired by Nahdi's public business profile, for academic purposes only. These are not official company figures, and the project is not affiliated with Nahdi Medical Company.

## Skills demonstrated
Local LLMs · AI agents and tool calling · multi-agent design · RAG and vector databases · SQL · data generation · dashboards · Python
