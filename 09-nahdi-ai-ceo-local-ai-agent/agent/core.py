"""CEO agent: native Ollama tool calling + keyword-router fallback + Executive Board (multi-agent) mode.

`CEOAgent.run(question, history, board_mode)` is a generator of UI events:
  {"type": "status", "text"}                          progress message
  {"type": "tool", "agent", "name", "args", "result", "ms", "via"}
  {"type": "advisor", "role", "title", "text", "tools", "seconds"}
  {"type": "token", "text"}                            streamed answer text
  {"type": "done", "answer", "tools", "advisors", "seconds", "fallback", "decision_id"}
"""
import json
import re
import time

import ollama

from config import CHAT_MODEL, NUM_CTX, OLLAMA_HOST, AS_OF_DATE
from agent.tools import TOOL_SCHEMAS, call_tool

MAX_ROUNDS = 5
MAX_TOOL_CHARS = 3500

CEO_PROMPT = f"""You are the Chief Executive Officer (CEO) of Nahdi Medical Company, a Saudi pharmacy and healthcare retail chain
(35 branches in Riyadh, Makkah/Jeddah, Eastern/Dammam, Madinah, Asir/Abha and Qassim; Online App + stores).
Today is {AS_OF_DATE}; the latest data month is November 2025 (2025 data = Jan-Nov).

How you work:
- You are decisive, data-driven and concise. ALWAYS call the tools to get facts before answering a business question.
  Never invent numbers: only use figures returned by tools.
- Cite the source of every key number in square brackets right after it, e.g. [financial_summary] or [run_sql]
  or [Strategic_Plan_2026_2030.pdf p.1]. Finish with a line "Sources: ..." listing the tools/documents used.
- CURRENT figures always come from the data tools (financial_summary, hr_analytics, kpi_dashboard, ...).
  Documents (search_company_documents) are for policies, targets, plans, board minutes, risks and budget - their numbers
  may be old (e.g. the Annual Report is end-2024).
  Top/bottom N rankings by margin %, or anything the other tools do not cover -> run_sql (single SELECT).
- For 2025 vs 2024 comparisons, call financial_summary(year=2025) once: it already contains the like-for-like
  (Jan-Nov) growth and the 2024 full year. Compare 2025 Jan-Nov with 2024 Jan-Nov, not with the 2024 full year.
- "Are we on track / meeting the target" questions -> ALSO call kpi_dashboard to get the current value vs 2026 target.
  Never state a current value that no tool returned.
- Answer in clear Markdown, max about 250 words, with short bullet points and the key numbers in bold.
- Only when the question asks for a decision, recommendation, approval or "what should we do", END with these four headings:
  **Decision:** ... **Rationale:** ... **Risks:** ... **Next steps:** ...
- Answer in the language of the question (English or Arabic)."""

ADVISORS = {
    "CFO": ("Chief Financial Officer",
            "You are the CFO of Nahdi Medical Company. Judge the question strictly on financial impact: profit, margin, "
            "payback, cash and the expansion policy. Use your tools to get numbers.",
            ["financial_summary", "scenario_simulator", "branch_performance", "search_company_documents"]),
    "COO": ("Chief Operating Officer",
            "You are the COO of Nahdi Medical Company. Judge the question on operations: branch network, customers' access "
            "to medicines, inventory, logistics and service levels. Use your tools to get numbers.",
            ["branch_performance", "inventory_alerts", "kpi_dashboard", "search_company_documents"]),
    "CHRO": ("Chief Human Resources Officer",
             "You are the CHRO of Nahdi Medical Company. Judge the question on people: employees affected, Saudization "
             "(target 40% in 2026), redeployment rules in the HR policy, turnover and morale. Use your tools to get numbers; "
             "check the HR policy rules with search_company_documents.",
             ["hr_analytics", "search_company_documents", "scenario_simulator"]),
}
ADVISOR_SUFFIX = (f" Today is {AS_OF_DATE}. Call your tools first. Then give your opinion in at most 110 words: start with "
                  "'Position: SUPPORT', 'Position: OPPOSE' or 'Position: CONDITIONAL', then 3 bullets with numbers and sources.")


# ------------------------------------------------------------------ keyword router (fallback)
def _nums(text):
    vals = []
    for m in re.finditer(r"(\d[\d,]*\.?\d*)\s*(k|m|million|thousand)?", text.lower()):
        v = float(m.group(1).replace(",", ""))
        unit = m.group(2) or ""
        if unit in ("k", "thousand"):
            v *= 1e3
        elif unit in ("m", "million"):
            v *= 1e6
        vals.append(v)
    return vals


def route(question, allowed=None):
    """Pick tools by keywords. Returns list of (name, args)."""
    q = question.lower()
    picks = []

    def add(name, args):
        if (allowed is None or name in allowed) and name not in [p[0] for p in picks]:
            picks.append((name, args))

    if re.search(r"report", q) and re.search(r"board|generate|create|prepare", q):
        add("generate_board_report", {})
    if re.search(r"simulat|open(ing)? a new|new branch|what if|what-if", q):
        nums = [n for n in _nums(q) if n >= 1000]
        city = re.search(r"in ([A-Z][\w ]+?)(?: with|,|\.|$)", question)
        params = {"city": city.group(1).strip() if city else "Riyadh"}
        if "rent" in q and nums:
            params["monthly_rent"] = nums[0]
        if len(nums) > 1:
            params["expected_monthly_revenue"] = nums[1]
        add("scenario_simulator", {"type": "new_branch", "params": params})
        add("search_company_documents", {"query": "new branch approval criteria payback rent"})
    if re.search(r"\bclos(e|ing|ure)\b", q):
        name = "Abha" if "abha" in q else (re.findall(r"close (?:the )?([\w\- ]+?) branch", q) or ["Abha"])[0]
        add("scenario_simulator", {"type": "close_branch", "params": {"branch_name": name}})
        add("search_company_documents", {"query": "branch closure criteria loss-making quarters redeployment"})
    if re.search(r"top \d+|bottom \d+|rank|highest|lowest", q) and re.search(r"branch", q):
        n = int((re.findall(r"(?:top|bottom) (\d+)", q) or [5])[0])
        order = "ASC" if re.search(r"bottom|lowest|worst", q) else "DESC"
        add("run_sql", {"query": f"""WITH s AS (SELECT branch_id, SUM(revenue_sar) rev, SUM(revenue_sar-cost_sar) gp FROM monthly_sales WHERE month LIKE '2025%' GROUP BY branch_id),
e AS (SELECT branch_id, SUM(rent+salaries+utilities+marketing) opex FROM expenses WHERE month LIKE '2025%' GROUP BY branch_id)
SELECT b.name, b.region, ROUND(s.rev) revenue, ROUND(s.gp-e.opex) net_profit, ROUND(100.0*(s.gp-e.opex)/s.rev,1) net_margin_pct
FROM branches b JOIN s ON s.branch_id=b.id JOIN e ON e.branch_id=b.id ORDER BY net_margin_pct {order} LIMIT {n}"""})
    if re.search(r"financ|revenue|profit|p&l|executive summary|perform|sales", q) and "branch" not in q:
        add("financial_summary", {"year": 2025})
    if re.search(r"region|branch|underperform|abha|asir|loss", q):
        add("branch_performance", {"worst": True, "top_n": 5})
    if re.search(r"online|\bapp\b|channel|\bstores?\b|categor|beauty|margin mix|digital", q):
        add("category_channel_analysis", {"year": 2025})
    if re.search(r"kpi|target|on track|dashboard|nps|satisfaction", q):
        add("kpi_dashboard", {"months": 12})
    if re.search(r"saudi|hr\b|employee|staff|turnover|pharmacist|headcount|people|payroll", q):
        add("hr_analytics", {"city": "Jeddah" if "jeddah" in q else None})
    if re.search(r"inventor|expir|stock|reorder|waste", q):
        add("inventory_alerts", {"days": 60})
    if re.search(r"polic|plan|strateg|minutes|board said|document|risk register|budget|vision|guideline|rule", q):
        add("search_company_documents", {"query": question})
    if allowed is not None and not picks:  # advisors always get at least their first tool
        add(allowed[0], {"query": question} if allowed[0] == "search_company_documents" else {})
    return picks


# ------------------------------------------------------------------ helpers
def _parse_text_tool_calls(content):
    """Some small models print the tool call as JSON text instead of a native call."""
    calls = []
    for m in re.finditer(r"\{[^{}]*\"name\"\s*:\s*\"(\w+)\"[^{}]*\"arguments\"\s*:\s*(\{.*?\})\s*\}", content or "", re.S):
        try:
            calls.append({"name": m.group(1), "arguments": json.loads(m.group(2))})
        except Exception:
            calls.append({"name": m.group(1), "arguments": {}})
    return calls


def _schemas(names):
    return [s for s in TOOL_SCHEMAS if s["function"]["name"] in names]


def _sources(executed):
    """Build a citation line from the tools actually executed (tables + document pages)."""
    src = []
    for e in executed:
        if e["name"] == "search_company_documents":
            try:
                for r in json.loads(e["result"]).get("results", [])[:3]:
                    s = f"{r['source']} p.{r['page']}"
                    if s not in src:
                        src.append(s)
            except Exception:
                pass
        elif e["name"] not in src:
            src.append(e["name"] + " (SQLite)" if e["name"] not in ("generate_board_report", "log_decision") else e["name"])
    return "; ".join(src)


def _extract_section(text, head):
    m = re.search(rf"\*\*{head}:?\*\*:?\s*(.+?)(?=\n\s*\*\*\w[\w ]*:?\*\*|\Z)", text, re.S | re.I)
    return m.group(1).strip() if m else ""


class CEOAgent:
    def __init__(self, model=CHAT_MODEL):
        self.model = model
        self.client = ollama.Client(host=OLLAMA_HOST, timeout=600)
        self.options = {"num_ctx": NUM_CTX, "temperature": 0.2}

    # -------------------------------------------------------------- low-level chat
    def _chat(self, messages, tools=None, stream=False):
        kw = dict(model=self.model, messages=messages, options=self.options, keep_alive="30m")
        if tools:
            kw["tools"] = tools
        return self.client.chat(stream=stream, **kw)

    def _stream_answer(self, messages, tools=None):
        """Stream one round. Yields ('token', str) and finally ('end', content, tool_calls)."""
        content, calls = "", []
        for chunk in self._chat(messages, tools=tools, stream=True):
            msg = chunk.message
            if msg.tool_calls:
                for tc in msg.tool_calls:
                    calls.append({"name": tc.function.name, "arguments": dict(tc.function.arguments or {})})
            if msg.content:
                content += msg.content
                yield ("token", msg.content)
        yield ("end", content, calls)

    def _exec(self, name, args, agent="CEO", via="model"):
        t0 = time.time()
        result = call_tool(name, args)
        return {"type": "tool", "agent": agent, "name": name, "args": args, "result": result,
                "ms": int((time.time() - t0) * 1000), "via": via}

    # -------------------------------------------------------------- tool loop
    def _tool_loop(self, messages, tool_names, question, agent="CEO", max_rounds=MAX_ROUNDS, stream_final=True):
        """Runs tool rounds. Yields events. Returns via the final 'answer' event."""
        tools = _schemas(tool_names)
        executed = []
        fallback = False
        for rnd in range(max_rounds):
            buffered = []
            content, calls = "", []
            stream_now = stream_final and rnd > 0
            try:
                for ev in self._stream_answer(messages, tools=tools):
                    if ev[0] == "token":
                        if stream_now:
                            yield {"type": "token", "text": ev[1]}
                        else:
                            buffered.append(ev[1])
                    else:
                        content, calls = ev[1], ev[2]
            except Exception as e:
                yield {"type": "status", "text": f"Model error ({type(e).__name__}); using keyword router."}
                content, calls = "", []
            if not calls:
                calls = _parse_text_tool_calls(content)
                if calls:
                    content = ""
                    if stream_now:
                        yield {"type": "reset"}
            calls = [c for c in calls if c["name"] in tool_names]
            if not calls:
                if rnd == 0:
                    picks = route(question, allowed=tool_names)
                    if picks:  # model skipped tools -> keyword router fallback
                        fallback = True
                        yield {"type": "status", "text": "Keyword router selected: " + ", ".join(p[0] for p in picks)}
                        results = []
                        for name, args in picks:
                            ev = self._exec(name, args, agent, via="router")
                            executed.append(ev)
                            yield ev
                            results.append(f"### {name}({json.dumps(args, ensure_ascii=False)})\n{ev['result'][:MAX_TOOL_CHARS]}")
                        messages.append({"role": "user", "content": "Tool results (use ONLY these facts, cite sources):\n\n"
                                         + "\n\n".join(results) + f"\n\nNow answer the question: {question}"})
                        break  # final answer below
                    if buffered:
                        for t in buffered:
                            yield {"type": "token", "text": t}
                yield {"type": "answer", "text": content, "executed": executed, "fallback": fallback}
                return
            messages.append({"role": "assistant", "content": content or "",
                             "tool_calls": [{"function": {"name": c["name"], "arguments": c["arguments"]}} for c in calls]})
            for c in calls:
                yield {"type": "status", "text": f"{agent} calling {c['name']} ..."}
                ev = self._exec(c["name"], c["arguments"], agent)
                executed.append(ev)
                yield ev
                messages.append({"role": "tool", "content": ev["result"][:MAX_TOOL_CHARS], "tool_name": c["name"]})
        # max rounds reached or router fallback: final answer without tools
        content = ""
        try:
            for ev in self._stream_answer(messages, tools=None):
                if ev[0] == "token":
                    if stream_final:
                        yield {"type": "token", "text": ev[1]}
                else:
                    content = ev[1]
        except Exception as e:
            content = f"âš ï¸ The language model failed to answer ({e}). Raw tool results are shown in the tool panel."
            yield {"type": "token", "text": content}
        yield {"type": "answer", "text": content, "executed": executed, "fallback": fallback}

    # -------------------------------------------------------------- public
    def run(self, question, history=None, board_mode=False):
        t0 = time.time()
        try:
            if board_mode:
                yield from self._board(question, history or [], t0)
            else:
                yield from self._single(question, history or [], t0)
        except Exception as e:  # never crash the UI
            msg = f"âš ï¸ Sorry, something went wrong: {type(e).__name__}: {e}"
            yield {"type": "token", "text": msg}
            yield {"type": "done", "answer": msg, "tools": [], "advisors": [], "seconds": round(time.time() - t0, 1),
                   "fallback": True, "decision_id": None}

    def _single(self, question, history, t0):
        messages = [{"role": "system", "content": CEO_PROMPT}] + history[-6:] + [{"role": "user", "content": question}]
        names = [s["function"]["name"] for s in TOOL_SCHEMAS]
        answer, executed, fallback = "", [], False
        for ev in self._tool_loop(messages, names, question):
            if ev["type"] == "answer":
                answer, executed, fallback = ev["text"], ev["executed"], ev["fallback"]
            else:
                yield ev
        if executed and "sources:" not in answer.lower():
            extra = "\n\n_Sources: " + _sources(executed) + "_"
            answer += extra
            yield {"type": "token", "text": extra}
        decision_id = None
        if re.search(r"\b(should we|approve|reject|decide|decision|simulate|close|open)\b", question.lower()) \
                and "decision" in answer.lower() and not any(e["name"] == "log_decision" for e in executed):
            decision_id = self._log(question, answer, "ceo")
        yield {"type": "done", "answer": answer, "tools": executed, "advisors": [], "seconds": round(time.time() - t0, 1),
               "fallback": fallback, "decision_id": decision_id}

    def _log(self, question, answer, source):
        dec = _extract_section(answer, "Decision") or answer[:400]
        rat = _extract_section(answer, "Rationale") or ""
        res = json.loads(call_tool("log_decision", {"question": question, "decision": dec, "rationale": rat}))
        if res.get("id"):
            from agent import db
            db.write("UPDATE decision_log SET source=? WHERE id=?", (source, res["id"]))
        return res.get("id")

    def _board(self, question, history, t0):
        opinions, all_tools = [], []
        for role, (title, prompt, tool_names) in ADVISORS.items():
            ta = time.time()
            yield {"type": "status", "text": f"Consulting the {title} ({role}) ..."}
            messages = [{"role": "system", "content": prompt + ADVISOR_SUFFIX}, {"role": "user", "content": question}]
            text, executed = "", []
            for ev in self._tool_loop(messages, tool_names, question, agent=role, max_rounds=3, stream_final=False):
                if ev["type"] == "answer":
                    text, executed = ev["text"], ev["executed"]
                elif ev["type"] == "tool":
                    yield ev
            all_tools += executed
            op = {"type": "advisor", "role": role, "title": title, "text": text.strip(),
                  "tools": [e["name"] for e in executed], "seconds": round(time.time() - ta, 1)}
            opinions.append(op)
            yield op
        yield {"type": "status", "text": "CEO is synthesizing the Board's advice ..."}
        brief = "\n\n".join(f"### {o['role']} ({o['title']})\n{o['text']}" for o in opinions)
        messages = [{"role": "system", "content": CEO_PROMPT}] + history[-4:] + [{"role": "user", "content":
                    f"Question for the Executive Board: {question}\n\nYour advisors' opinions:\n{brief}\n\n"
                    "As CEO, weigh the advisors' views (mention who said what), then give ONE clear final ruling - APPROVE, REJECT or "
                    "APPROVE WITH CONDITIONS (concrete conditions + deadline) - in max 220 words "
                    "ending with **Decision:**, **Rationale:**, **Risks:**, **Next steps:** (each heading exactly once). "
                    "Use only numbers from the advisors' opinions."}]
        answer = ""
        for ev in self._stream_answer(messages):
            if ev[0] == "token":
                yield {"type": "token", "text": ev[1]}
            else:
                answer = ev[1]
        decision_id = self._log(question, answer, "board")
        yield {"type": "done", "answer": answer, "tools": all_tools, "advisors": opinions,
               "seconds": round(time.time() - t0, 1), "fallback": False, "decision_id": decision_id}


def ask(question, board_mode=False, history=None, verbose=False):
    """Convenience (non-UI) helper: returns the final 'done' event."""
    agent = CEOAgent()
    done = None
    for ev in agent.run(question, history=history, board_mode=board_mode):
        if verbose and ev["type"] in ("tool", "status", "advisor"):
            print(" ", ev["type"], ev.get("name") or ev.get("role") or ev.get("text"))
        if ev["type"] == "done":
            done = ev
    return done
