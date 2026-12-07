"""Run the 10 demo questions through the agent and save results to demo_test_results.md.

Usage:  python tests/run_demo_questions.py            (all)
        python tests/run_demo_questions.py 3 7         (only questions 3 and 7)
"""
import json
import os
import sys
import time
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import BASE_DIR, CHAT_MODEL  # noqa: E402
from agent.core import ask  # noqa: E402

QUESTIONS = [
    ("Give me an executive summary of our financial performance in 2025 vs 2024.", False),
    ("Which region is underperforming and why? What should we do?", False),
    ("How is our online app channel doing compared to stores?", False),
    ("What does our strategic plan say about digital health, and are we on track?", False),
    ("Are there inventory risks I should worry about this month?", False),
    ("What is our Saudization rate and are we meeting the 2026 target per HR policy?", False),
    ("Should we close the loss-making branches in Abha?", True),
    ("Simulate opening a new branch in North Riyadh with 40,000 SAR monthly rent and 450,000 SAR expected monthly "
     "revenue. Approve or reject based on the expansion policy.", False),
    ("Generate a board report for the next board meeting.", False),
    ("Top 5 branches by profit margin in 2025", False),
]


def main():
    only = {int(a) for a in sys.argv[1:]} or set(range(1, 11))
    out_path = os.path.join(BASE_DIR, "demo_test_results.md")
    parts = {}
    if os.path.exists(os.path.join(BASE_DIR, "logs", "demo_parts.json")):
        parts = json.load(open(os.path.join(BASE_DIR, "logs", "demo_parts.json"), encoding="utf-8"))
    for i, (q, board) in enumerate(QUESTIONS, 1):
        if i not in only:
            continue
        print(f"\n=== Q{i}: {q}  (board={board})")
        t0 = time.time()
        done = ask(q, board_mode=board, verbose=True)
        secs = time.time() - t0
        md = [f"## Q{i}. {q}", "", f"- Mode: {'Executive Board (CFO + COO + CHRO -> CEO)' if board else 'CEO agent'}",
              f"- Response time: {secs:.1f} s", f"- Keyword-router fallback used: {done['fallback']}",
              "- Tools called: " + (", ".join(f"`{t['agent']}:{t['name']}`" for t in done["tools"]) or "none")]
        if done.get("decision_id"):
            md.append(f"- Logged to decision_log id {done['decision_id']}")
        for a in done.get("advisors", []):
            md += ["", f"**{a['role']} opinion** ({a['seconds']} s, tools: {', '.join(a['tools'])}):", "", a["text"]]
        md += ["", "**Answer:**", "", done["answer"].strip(), "", "---", ""]
        parts[str(i)] = "\n".join(md)
        with open(os.path.join(BASE_DIR, "logs", "response_times.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps({"ts": datetime.now().isoformat(timespec="seconds"), "question": q[:120],
                                "seconds": round(secs, 1), "mode": "board" if board else "ceo",
                                "tools": len(done["tools"])}) + "\n")
        print(done["answer"][:1500])
        print(f"[{secs:.1f}s]")
        json.dump(parts, open(os.path.join(BASE_DIR, "logs", "demo_parts.json"), "w", encoding="utf-8"), ensure_ascii=False)
    header = [f"# Demo Test Results", "", f"Model: `{CHAT_MODEL}` via Ollama (local). Generated {datetime.now():%Y-%m-%d %H:%M}.",
              "All 10 questions were run through the real agent (`agent/core.py`) by `tests/run_demo_questions.py`.", "", "---", ""]
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(header) + "\n".join(parts[k] for k in sorted(parts, key=int)))
    print("\nSaved", out_path)


if __name__ == "__main__":
    main()
