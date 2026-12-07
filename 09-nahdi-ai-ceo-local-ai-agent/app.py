"""Nahdi AI CEO — Streamlit UI. Run:  streamlit run app.py   (or run.bat / run.sh)"""
import json
import os
import time
from datetime import datetime

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from config import (CHAT_MODEL, EMBED_MODEL, COMPANY, DISCLAIMER, COURSE, DOCS_DIR, REPORTS_DIR, LOGS_DIR,
                    OLLAMA_HOST, AS_OF_DATE)

st.set_page_config(page_title="Nahdi AI CEO", page_icon="💊", layout="wide")

GREEN, GREEN2, LIGHT, AMBER, RED = "#00843D", "#36A86B", "#E8F5EC", "#E8A33D", "#C0392B"
RT_LOG = os.path.join(LOGS_DIR, "response_times.jsonl")

st.markdown(f"""
<style>
  .block-container {{padding-top: 1.2rem;}}
  .nahdi-banner {{background: linear-gradient(90deg,{GREEN},{GREEN2}); color:white; padding:14px 22px; border-radius:12px;
                  margin-bottom: 14px;}}
  .nahdi-banner h1 {{color:white; font-size:1.6rem; margin:0;}}
  .nahdi-banner p {{color:#E8F5EC; margin:0; font-size:0.9rem;}}
  .badge {{display:inline-block; background:{LIGHT}; color:{GREEN}; border:1px solid {GREEN}; border-radius:14px;
           padding:2px 10px; font-size:0.8rem; font-weight:600; margin:2px 0;}}
  .kpi {{background:white; border:1px solid #E3EDE6; border-left:5px solid {GREEN}; border-radius:10px; padding:10px 14px;}}
  .kpi .v {{font-size:1.3rem; font-weight:700; color:#1d2b22;}}
  .kpi .l {{font-size:0.8rem; color:#5b6b61;}}
  .kpi .d {{font-size:0.78rem;}}
  .advisor {{background:#FAFCFB; border:1px solid #DCEBE1; border-top:4px solid {GREEN}; border-radius:10px; padding:10px 12px;
             font-size:0.88rem; height:100%;}}
  .footer {{color:#7a867f; font-size:0.75rem; text-align:center; margin-top:30px; border-top:1px solid #e6ece8; padding-top:8px;}}
</style>""", unsafe_allow_html=True)


# ------------------------------------------------------------------ cached resources
@st.cache_resource(show_spinner=False)
def get_agent():
    from agent.core import CEOAgent
    return CEOAgent()


@st.cache_resource(show_spinner=False)
def get_sysinfo():
    from agent import sysinfo
    return sysinfo.get()


@st.cache_data(ttl=30, show_spinner=False)
def ollama_status():
    try:
        import ollama
        names = [m.model for m in ollama.Client(host=OLLAMA_HOST, timeout=3).list().models]
        return True, names
    except Exception:
        return False, []


@st.cache_data(ttl=120, show_spinner=False)
def sql(query, params=()):
    from agent import db
    return db.q(query, params)


def banner(title, subtitle):
    st.markdown(f"<div class='nahdi-banner'><h1>{title}</h1><p>{subtitle}</p></div>", unsafe_allow_html=True)


def kpi_card(col, label, value, delta=None, good=True):
    d = ""
    if delta is not None:
        color = GREEN if good else RED
        d = f"<div class='d' style='color:{color}'>{delta}</div>"
    col.markdown(f"<div class='kpi'><div class='l'>{label}</div><div class='v'>{value}</div>{d}</div>", unsafe_allow_html=True)


def style_fig(fig, h=330):
    fig.update_layout(height=h, margin=dict(l=10, r=10, t=40, b=10), plot_bgcolor="white", paper_bgcolor="white",
                      font=dict(size=12), legend=dict(orientation="h", y=-0.2), title_font=dict(size=15))
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(gridcolor="#EEF2EF")
    return fig


def log_rt(question, seconds, mode, n_tools):
    with open(RT_LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps({"ts": datetime.now().isoformat(timespec="seconds"), "question": question[:120],
                            "seconds": seconds, "mode": mode, "tools": n_tools}) + "\n")


# ------------------------------------------------------------------ sidebar
info = get_sysinfo()
ok, models = ollama_status()
with st.sidebar:
    st.markdown(f"<h2 style='color:{GREEN};margin-bottom:0'>💊 {COMPANY}</h2>"
                "<div style='color:#5b6b61;font-size:0.85rem'>Local AI CEO Agent</div>", unsafe_allow_html=True)
    st.markdown("<span class='badge'>🔒 Running 100% locally</span>", unsafe_allow_html=True)
    page = st.radio("Navigate", ["💬 CEO Chat", "📊 Executive Dashboard", "🧪 Decision Lab", "📚 Knowledge Base",
                                 "📄 Reports", "🗂️ Decision Log", "🏗️ System Architecture"], label_visibility="collapsed")
    st.divider()
    st.markdown(f"**Model:** `{CHAT_MODEL}`  \n**Embeddings:** `{EMBED_MODEL}`")
    st.markdown(("🟢 Ollama online" if ok else "🔴 Ollama offline — start it with run.bat") +
                (f" · {len(models)} models" if ok else ""))
    st.markdown(f"**Hardware**  \n{info.get('cpu','?')}  \n{info.get('ram_gb','?')} GB RAM · "
                f"{info.get('gpu','?')} ({info.get('vram_gb','?')} GB VRAM)  \n{info.get('os','')}")
    st.caption(f"Data as of {AS_OF_DATE}")
    st.divider()
    st.caption("⚠️ " + DISCLAIMER)
    st.caption(COURSE)


def footer():
    st.markdown(f"<div class='footer'>⚠️ {DISCLAIMER}<br>{COURSE} · Powered by Ollama ({CHAT_MODEL}), ChromaDB, SQLite & "
                "Streamlit — no cloud APIs</div>", unsafe_allow_html=True)


# ------------------------------------------------------------------ helpers for agent output
def render_tools(tools, key=""):
    if not tools:
        return
    with st.expander(f"🔧 Tools called ({len(tools)}) — inputs & outputs"):
        for i, t in enumerate(tools, 1):
            via = " · via keyword router" if t.get("via") == "router" else ""
            st.markdown(f"**{i}. `{t['name']}`** — agent: {t['agent']} · {t['ms']} ms{via}")
            st.code(json.dumps(t["args"], ensure_ascii=False), language="json")
            res = t["result"]
            try:
                res = json.dumps(json.loads(res), indent=1, ensure_ascii=False)
            except Exception:
                pass
            st.code(res[:4000] + ("\n..." if len(res) > 4000 else ""), language="json")


def render_advisors(advisors):
    if not advisors:
        return
    st.markdown("**🏛️ Executive Board opinions**")
    cols = st.columns(len(advisors))
    icons = {"CFO": "💰", "COO": "🏬", "CHRO": "👥"}
    for c, a in zip(cols, advisors):
        with c:
            with st.container(border=True):
                st.markdown(f"**{icons.get(a['role'], '🧑‍💼')} {a['role']}** · {a['title']}")
                st.caption(f"{a['seconds']} s · tools: {', '.join(a['tools']) or 'none'}")
                st.markdown(a["text"] or "_no opinion_")


def run_agent(question, board_mode, history):
    """Stream an agent run into the current container. Returns the 'done' event."""
    agent = get_agent()
    status = st.status("CEO is thinking ..." if not board_mode else "Convening the Executive Board ...", expanded=board_mode)
    adv_box = st.container()
    answer_ph = st.empty()
    text, done, advisors = "", None, []
    for ev in agent.run(question, history=history, board_mode=board_mode):
        t = ev["type"]
        if t == "status":
            status.update(label=ev["text"])
            status.write("• " + ev["text"])
        elif t == "tool":
            status.write(f"✅ `{ev['agent']}` → `{ev['name']}` ({ev['ms']} ms)")
        elif t == "advisor":
            advisors.append(ev)
            status.write(f"🗣️ {ev['role']} gave an opinion ({ev['seconds']} s)")
        elif t == "reset":
            text = ""
        elif t == "token":
            text += ev["text"]
            answer_ph.markdown(text + "▌")
        elif t == "done":
            done = ev
    status.update(label=f"Done in {done['seconds']} s · {len(done['tools'])} tool calls", state="complete", expanded=False)
    with adv_box:
        render_advisors(advisors)
    answer_ph.markdown(done["answer"])
    return done


# ================================================================== PAGES
if page == "💬 CEO Chat":
    banner("💬 CEO Chat", "Ask the AI CEO anything about Nahdi — finance, branches, online, HR, inventory, policies, decisions.")
    if "messages" not in st.session_state:
        st.session_state.messages = []
    c1, c3 = st.columns([5, 1])
    board_mode = c1.toggle("🏛️ Executive Board mode (CFO + COO + CHRO advise the CEO)", value=False)
    if c3.button("🧹 Clear chat"):
        st.session_state.messages = []
        st.rerun()
    if not ok:
        st.error("Ollama is not running. Start it (run.bat does this automatically) and refresh.")

    if not st.session_state.messages:
        st.markdown("**Try one of these:**")
        samples = ["Give me an executive summary of our financial performance in 2025 vs 2024.",
                   "Which region is underperforming and why? What should we do?",
                   "Are there inventory risks I should worry about this month?",
                   "Top 5 branches by profit margin in 2025"]
        cols = st.columns(2)
        for i, s in enumerate(samples):
            if cols[i % 2].button(s, key=f"s{i}", use_container_width=True):
                st.session_state.pending = s
                st.rerun()

    for i, m in enumerate(st.session_state.messages):
        with st.chat_message(m["role"], avatar="🧑‍💼" if m["role"] == "user" else "💊"):
            if m["role"] == "assistant":
                render_advisors(m.get("advisors"))
            st.markdown(m["content"])
            if m["role"] == "assistant":
                st.caption(f"⏱️ {m.get('seconds', '?')} s · {'Executive Board' if m.get('advisors') else 'CEO agent'}"
                           + (" · keyword-router fallback" if m.get("fallback") else "")
                           + (f" · decision #{m['decision_id']} logged" if m.get("decision_id") else ""))
                render_tools(m.get("tools"), key=str(i))

    prompt = st.chat_input("Ask the CEO ...")
    if st.session_state.get("pending"):
        prompt = st.session_state.pop("pending")
    if prompt:
        history = [{"role": m["role"], "content": m["content"]} for m in st.session_state.messages][-6:]
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user", avatar="🧑‍💼"):
            st.markdown(prompt)
        with st.chat_message("assistant", avatar="💊"):
            done = run_agent(prompt, board_mode, history)
            st.caption(f"⏱️ {done['seconds']} s")
            render_tools(done["tools"], key="live")
        st.session_state.messages.append({"role": "assistant", "content": done["answer"], "tools": done["tools"],
                                          "advisors": done["advisors"], "seconds": done["seconds"],
                                          "fallback": done["fallback"], "decision_id": done["decision_id"]})
        log_rt(prompt, done["seconds"], "board" if board_mode else "ceo", len(done["tools"]))

# ------------------------------------------------------------------
elif page == "📊 Executive Dashboard":
    banner("📊 Executive Dashboard", f"Company performance Jan 2023 – Nov 2025 · simulated data")
    fin = sql("""SELECT substr(month,1,4) yr, SUM(revenue_sar) rev, SUM(revenue_sar-cost_sar) gp,
                 SUM(CASE WHEN channel='Online App' THEN revenue_sar ELSE 0 END) onl FROM monthly_sales
                 WHERE CAST(substr(month,6,2) AS INT)<=11 GROUP BY yr""").set_index("yr")
    ex = sql("SELECT substr(month,1,4) yr, SUM(rent+salaries+utilities+marketing) ox FROM expenses "
             "WHERE CAST(substr(month,6,2) AS INT)<=11 GROUP BY yr").set_index("yr")
    k = sql("SELECT * FROM kpis ORDER BY month")
    last, prev = k.iloc[-1], k.iloc[-13]
    r25, r24 = fin.loc["2025"], fin.loc["2024"]
    n25, n24 = r25.gp - ex.loc["2025"].ox, r24.gp - ex.loc["2024"].ox
    cols = st.columns(6)
    kpi_card(cols[0], "Revenue 2025 YTD", f"{r25.rev/1e6:,.1f}M SAR", f"▲ {100*(r25.rev/r24.rev-1):.1f}% vs Jan–Nov 2024")
    kpi_card(cols[1], "Net profit 2025 YTD", f"{n25/1e6:,.1f}M SAR", f"▲ {100*(n25/n24-1):.1f}% YoY")
    kpi_card(cols[2], "Gross margin", f"{100*r25.gp/r25.rev:.1f}%", "target 33%", good=100 * r25.gp / r25.rev >= 33)
    kpi_card(cols[3], "Online share (Nov)", f"{last.online_share_pct:.1f}%", f"target 22% · was {prev.online_share_pct:.1f}%",
             good=last.online_share_pct >= 22)
    kpi_card(cols[4], "NPS", f"{last.nps:.0f}", f"target 65 · was {prev.nps:.0f}", good=last.nps >= 65)
    kpi_card(cols[5], "Saudization", f"{last.saudization_pct:.1f}%", "target 40%", good=last.saudization_pct >= 40)
    st.write("")

    m = sql("SELECT month, channel, SUM(revenue_sar)/1e6 rev FROM monthly_sales GROUP BY month, channel ORDER BY month")
    c1, c2 = st.columns([3, 2])
    fig = px.area(m, x="month", y="rev", color="channel", title="Monthly revenue by channel (SAR M)",
                  color_discrete_map={"Store": GREEN, "Online App": AMBER})
    c1.plotly_chart(style_fig(fig), use_container_width=True)
    y = sql("""SELECT substr(month,1,4) yr, channel, SUM(revenue_sar)/1e6 rev FROM monthly_sales
               WHERE CAST(substr(month,6,2) AS INT)<=11 GROUP BY yr, channel""")
    fig = px.bar(y, x="yr", y="rev", color="channel", barmode="group", title="Online vs Store (Jan–Nov, SAR M)",
                 color_discrete_map={"Store": GREEN, "Online App": AMBER}, text_auto=".0f")
    c2.plotly_chart(style_fig(fig), use_container_width=True)

    reg = sql("""WITH s AS (SELECT branch_id, SUM(revenue_sar) rev, SUM(revenue_sar-cost_sar) gp FROM monthly_sales WHERE month LIKE '2025%' GROUP BY branch_id),
                 e AS (SELECT branch_id, SUM(rent+salaries+utilities+marketing) ox FROM expenses WHERE month LIKE '2025%' GROUP BY branch_id)
                 SELECT b.region, COUNT(*) branches, SUM(s.rev)/1e6 rev, 100.0*SUM(s.gp-e.ox)/SUM(s.rev) net_margin
                 FROM branches b JOIN s ON s.branch_id=b.id JOIN e ON e.branch_id=b.id GROUP BY b.region ORDER BY net_margin""")
    c1, c2, c3 = st.columns(3)
    fig = px.bar(reg, x="net_margin", y="region", orientation="h", title="Net margin by region, 2025 YTD (%)",
                 text_auto=".1f", color=reg.net_margin.apply(lambda v: "Loss" if v < 0 else "Profit"),
                 color_discrete_map={"Loss": RED, "Profit": GREEN})
    fig.update_layout(showlegend=False)
    c1.plotly_chart(style_fig(fig), use_container_width=True)
    cat = sql("SELECT category, 100.0*SUM(revenue_sar-cost_sar)/SUM(revenue_sar) gm, SUM(revenue_sar)/1e6 rev "
              "FROM monthly_sales WHERE month LIKE '2025%' GROUP BY category ORDER BY gm")
    fig = px.bar(cat, x="gm", y="category", orientation="h", title="Gross margin by category (%)", text_auto=".1f",
                 color="gm", color_continuous_scale=["#BFE3CC", GREEN])
    fig.update_layout(coloraxis_showscale=False)
    c2.plotly_chart(style_fig(fig), use_container_width=True)
    fig = go.Figure()
    fig.add_scatter(x=k.month, y=k.saudization_pct, name="Saudization %", line=dict(color=GREEN, width=3))
    fig.add_hline(y=40, line_dash="dash", line_color=RED, annotation_text="2026 target 40%")
    fig.update_layout(title="Saudization vs 2026 target")
    c3.plotly_chart(style_fig(fig), use_container_width=True)

    c1, c2 = st.columns(2)
    otc = sql("SELECT month, SUM(revenue_sar)/1e6 rev FROM monthly_sales WHERE category='OTC' GROUP BY month")
    fig = px.line(otc, x="month", y="rev", title="OTC revenue — winter cold & flu peaks (SAR M)", markers=True,
                  color_discrete_sequence=[GREEN])
    c1.plotly_chart(style_fig(fig, 300), use_container_width=True)
    fig = go.Figure()
    fig.add_scatter(x=k.month, y=k.nps, name="NPS", line=dict(color=GREEN))
    fig.add_scatter(x=k.month, y=k.online_share_pct, name="Online share %", line=dict(color=AMBER))
    fig.update_layout(title="NPS and online share trend")
    c2.plotly_chart(style_fig(fig, 300), use_container_width=True)

    st.markdown("#### 2026 scorecard")
    from agent.tools import kpi_dashboard
    sc = pd.DataFrame(json.loads(kpi_dashboard(12))["vs_2026_targets"])
    st.dataframe(sc.style.map(lambda v: f"color: {GREEN if v == 'ON TRACK' else RED}; font-weight:600", subset=["status"]),
                 use_container_width=True, hide_index=True)

# ------------------------------------------------------------------
elif page == "🧪 Decision Lab":
    banner("🧪 Decision Lab", "What-if scenarios with policy checks — then ask the Executive Board for a ruling.")
    from agent.tools import scenario_simulator
    branches = sql("SELECT name FROM branches ORDER BY name").name.tolist()
    tab1, tab2, tab3, tab4 = st.tabs(["🏪 Open new branch", "🚪 Close branch", "🏷️ Price change", "📣 Marketing budget"])
    with tab1:
        with st.form("nb"):
            c1, c2, c3, c4 = st.columns(4)
            city = c1.text_input("City / district", "North Riyadh")
            rent = c2.number_input("Monthly rent (SAR)", 5000, 300000, 40000, 1000)
            rev = c3.number_input("Expected monthly revenue (SAR)", 50000, 5000000, 450000, 10000)
            capex = c4.number_input("Capex (SAR)", 200000, 10000000, 1800000, 50000)
            go_ = st.form_submit_button("Simulate", type="primary")
        if go_:
            st.session_state.lab = ("new_branch", {"city": city, "monthly_rent": rent, "expected_monthly_revenue": rev, "capex": capex},
                                    f"Should we open a new branch in {city} with {rent:,.0f} SAR monthly rent and {rev:,.0f} SAR "
                                    f"expected monthly revenue (capex {capex:,.0f} SAR)? Approve or reject based on the expansion policy.")
    with tab2:
        with st.form("cb"):
            b = st.selectbox("Branch", branches, index=branches.index("Abha - Al Muftaha") if "Abha - Al Muftaha" in branches else 0)
            go_ = st.form_submit_button("Simulate", type="primary")
        if go_:
            st.session_state.lab = ("close_branch", {"branch_name": b}, f"Should we close the {b} branch?")
    with tab3:
        with st.form("pc"):
            pct = st.slider("Price change on non-prescription items (%)", -15, 15, 3)
            el = st.slider("Price elasticity", -2.0, 0.0, -0.8, 0.1)
            go_ = st.form_submit_button("Simulate", type="primary")
        if go_:
            st.session_state.lab = ("price_change", {"price_change_pct": pct, "elasticity": el},
                                    f"Should we change non-prescription prices by {pct}%?")
    with tab4:
        with st.form("mk"):
            pct = st.slider("Marketing budget change (%)", -50, 100, 20)
            roi = st.slider("Revenue per extra SAR of marketing", 0.5, 8.0, 3.5, 0.5)
            go_ = st.form_submit_button("Simulate", type="primary")
        if go_:
            st.session_state.lab = ("marketing_change", {"marketing_change_pct": pct, "revenue_per_sar": roi},
                                    f"Should we change the marketing budget by {pct}%?")

    if st.session_state.get("lab"):
        typ, params, question = st.session_state.lab
        res = json.loads(scenario_simulator(typ, params))
        st.markdown("### Result")
        if typ == "new_branch":
            v = res["policy_verdict"]
            st.markdown(f"<h3 style='color:{GREEN if v == 'APPROVE' else RED}'>Policy verdict: {v}</h3>", unsafe_allow_html=True)
            cols = st.columns(5)
            kpi_card(cols[0], "Monthly net profit", res["monthly_net_profit"])
            kpi_card(cols[1], "Payback (months)", res["payback_months"], "policy ≤ 36",
                     good=isinstance(res["payback_months"], float) and res["payback_months"] <= 36)
            kpi_card(cols[2], "Rent / revenue", f"{res['rent_to_revenue_pct']}%", "policy ≤ 10%", good=res["rent_to_revenue_pct"] <= 10)
            kpi_card(cols[3], "City benchmark revenue", res.get("city_benchmark_avg_monthly_revenue_per_branch_2025") or "n/a")
            kpi_card(cols[4], "Revenue needed (36m payback)", res["revenue_needed_for_36m_payback"])
            st.write("")
            st.table(pd.DataFrame([{"criterion": k2, "met": "✅" if v2 else "❌"}
                                   for k2, v2 in res["policy_checks (Expansion_Approval_Policy.pdf)"].items()]))
        elif typ == "close_branch" and "results" in res:
            r = res["results"][0]
            cols = st.columns(4)
            kpi_card(cols[0], "Net profit 2025 YTD", r["net_profit_2025_ytd"], good=False)
            kpi_card(cols[1], "Loss quarters (recent)", r["loss_quarters_in_last_4"])
            kpi_card(cols[2], "Annual profit gain if closed", r["annual_profit_improvement_if_closed"])
            kpi_card(cols[3], "Saudi staff to redeploy", r["saudi_employees_to_redeploy"])
            st.write("")
            qd = pd.DataFrame({"quarter": list(r["quarterly_net_profit"].keys()),
                               "net": [float(x.split()[0].replace("K", "e3").replace("M", "e6")) for x in r["quarterly_net_profit"].values()]})
            st.plotly_chart(style_fig(px.bar(qd, x="quarter", y="net", title="Quarterly net profit (SAR)",
                                             color_discrete_sequence=[RED]), 280), use_container_width=True)
        with st.expander("Full simulator output (JSON)", expanded=typ in ("price_change", "marketing_change")):
            st.json(res)
        st.divider()
        st.markdown(f"**Board question:** _{question}_")
        if st.button("🏛️ Ask the Board", type="primary"):
            done = run_agent(question, True, [])
            log_rt(question, done["seconds"], "board", len(done["tools"]))
            st.success(f"Decision logged (#{done['decision_id']}) in {done['seconds']} s")
            render_tools(done["tools"], key="lab")

# ------------------------------------------------------------------
elif page == "📚 Knowledge Base":
    banner("📚 Knowledge Base", "Company documents indexed in ChromaDB with nomic-embed-text (local RAG).")
    from agent import rag
    c1, c2 = st.columns([3, 2])
    with c1:
        st.markdown("#### Indexed documents")
        try:
            docs = rag.indexed_documents()
            files = {f: os.path.getsize(os.path.join(DOCS_DIR, f)) for f in os.listdir(DOCS_DIR)}
            st.dataframe(pd.DataFrame([{"document": d, "chunks": n, "size_kb": round(files.get(d, 0) / 1024, 1)}
                                       for d, n in docs.items()]), use_container_width=True, hide_index=True)
            st.caption(f"{len(docs)} documents · {sum(docs.values())} chunks (~800 chars, 150 overlap) · source + page stored as metadata")
        except Exception as e:
            st.error(f"Vector store error: {e}")
    with c2:
        st.markdown("#### Upload a new document")
        up = st.file_uploader("PDF, Excel, TXT or MD", type=["pdf", "xlsx", "txt", "md"])
        if up and st.button("Index now", type="primary"):
            path = os.path.join(DOCS_DIR, os.path.basename(up.name))
            with open(path, "wb") as f:
                f.write(up.getbuffer())
            with st.spinner("Embedding locally ..."):
                try:
                    n = rag.index_file(path)
                    st.success(f"Indexed {up.name}: {n} chunks. The CEO agent can use it immediately.")
                except Exception as e:
                    st.error(f"Failed: {e}")
    st.markdown("#### Test semantic search")
    qtext = st.text_input("Search query", "What are the criteria to approve a new branch?")
    if qtext:
        t0 = time.time()
        hits = rag.search(qtext, k=5)
        st.caption(f"{len(hits)} chunks in {1000*(time.time()-t0):.0f} ms")
        for h in hits:
            with st.container(border=True):
                st.markdown(f"**{h['source']}** · page {h['page']} · relevance {h['score']}")
                st.write(h["text"])

# ------------------------------------------------------------------
elif page == "📄 Reports":
    banner("📄 Board Reports", "Generate a PDF executive report with charts for the next board meeting.")
    if st.button("📄 Generate board report", type="primary"):
        with st.spinner("Building report ..."):
            from agent.report import build_board_report
            p = build_board_report()
        st.success(f"Created {os.path.basename(p)}")
    reps = sorted([f for f in os.listdir(REPORTS_DIR) if f.endswith(".pdf")], reverse=True)
    if not reps:
        st.info("No reports yet.")
    for f in reps[:10]:
        c1, c2 = st.columns([4, 1])
        c1.markdown(f"📄 **{f}** · {os.path.getsize(os.path.join(REPORTS_DIR, f))/1024:.0f} KB")
        with open(os.path.join(REPORTS_DIR, f), "rb") as fh:
            c2.download_button("Download", fh.read(), file_name=f, mime="application/pdf", key=f)

# ------------------------------------------------------------------
elif page == "🗂️ Decision Log":
    banner("🗂️ Decision Log", "Every decision taken by the AI CEO / Executive Board is recorded in SQLite (decision_log).")
    from agent import db
    dl = db.q("SELECT id, timestamp, source, question, decision, rationale FROM decision_log ORDER BY id DESC")
    st.metric("Decisions logged", len(dl))
    st.dataframe(dl, use_container_width=True, hide_index=True,
                 column_config={"decision": st.column_config.TextColumn(width="large"),
                                "rationale": st.column_config.TextColumn(width="large")})

# ------------------------------------------------------------------
elif page == "🏗️ System Architecture":
    banner("🏗️ System Architecture", "Everything runs on this computer — no cloud APIs, no internet calls.")
    st.graphviz_chart(f"""
    digraph G {{
      rankdir=TB; bgcolor="white"; nodesep=0.35; ranksep=0.45; node [shape=box, style="rounded,filled", fontname="Helvetica", fontsize=11, color="{GREEN}", fillcolor="{LIGHT}"];
      edge [color="#7a867f"];
      user [label="👤 CEO / User", fillcolor="white"];
      ui [label="Streamlit UI\\n(app.py)\\nChat · Dashboard · Decision Lab\\nKnowledge Base · Reports · Log"];
      agent [label="CEO Agent (agent/core.py)\\nOllama {CHAT_MODEL}\\nnative tool calling\\n+ keyword-router fallback", fillcolor="#CFEBD9"];
      board [label="Executive Board mode\\nCFO · COO · CHRO advisors\\n→ CEO synthesis"];
      tools [label="11 Tools (agent/tools.py)\\nfinancial_summary · branch_performance\\ncategory_channel_analysis · kpi_dashboard\\nhr_analytics · inventory_alerts · run_sql\\nscenario_simulator · search_company_documents\\ngenerate_board_report · log_decision"];
      sqlite [label="SQLite\\ndata/nahdi.db\\nsales · expenses · HR · inventory\\nKPIs · targets · decision_log", shape=cylinder];
      chroma [label="ChromaDB\\nvectorstore/\\n{EMBED_MODEL} embeddings", shape=cylinder];
      docs [label="docs/\\n7 PDFs + Budget_2026.xlsx", shape=folder];
      rep [label="Report generator\\nreportlab + matplotlib\\n→ reports/*.pdf", shape=note];
      ollama [label="Ollama server\\nlocalhost:11434\\nGPU: {info.get('gpu','')}", fillcolor="#FFF4E0", color="{AMBER}"];
      user -> ui -> agent; agent -> board [style=dashed]; board -> tools; agent -> tools;
      tools -> sqlite; tools -> chroma; tools -> rep; docs -> chroma [label="ingest.py"];
      agent -> ollama [dir=both, style=dashed]; chroma -> ollama [dir=both, style=dashed, label="embed"];
    }}""", use_container_width=True)
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("#### 🖥️ Hardware")
        st.table(pd.DataFrame({"Component": ["CPU", "Cores / threads", "RAM", "GPU", "VRAM", "OS", "Python"],
                               "Value": [info.get("cpu"), f"{info.get('cores')} / {info.get('threads')}", f"{info.get('ram_gb')} GB",
                                         info.get("gpu"), f"{info.get('vram_gb')} GB", info.get("os"), info.get("python")]}))
        st.markdown(f"**Chat model:** `{CHAT_MODEL}` (Q4 quantized, ~4.7 GB → fits fully in 8 GB VRAM)  \n"
                    f"**Embedding model:** `{EMBED_MODEL}` (768-dim)  \n**Ollama:** {'🟢 online' if ok else '🔴 offline'} · "
                    f"{', '.join(models)}")
    with c2:
        st.markdown("#### ⏱️ Response-time statistics")
        if os.path.exists(RT_LOG):
            rt = pd.DataFrame([json.loads(l) for l in open(RT_LOG, encoding="utf-8") if l.strip()])
            a, b, c = st.columns(3)
            a.metric("Questions answered", len(rt))
            b.metric("Avg (CEO mode)", f"{rt[rt['mode'] == 'ceo'].seconds.mean():.1f} s" if (rt["mode"] == "ceo").any() else "–")
            c.metric("Avg (Board mode)", f"{rt[rt['mode'] == 'board'].seconds.mean():.1f} s" if (rt["mode"] == "board").any() else "–")
            fig = px.bar(rt.tail(20), x=rt.tail(20).index.astype(str), y="seconds", color="mode", hover_data=["question"],
                         color_discrete_map={"ceo": GREEN, "board": AMBER}, title="Last 20 answers (seconds)")
            fig.update_xaxes(title="question #")
            st.plotly_chart(style_fig(fig, 280), use_container_width=True)
        else:
            st.info("Ask a few questions in CEO Chat to see response times here.")

footer()
