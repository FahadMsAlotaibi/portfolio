"""Capture real screenshots of the running Nahdi AI CEO app (Playwright, headless Chromium, 1600x900 @2x).

Prerequisites: Ollama running and the app up on http://localhost:8501.
Usage:  python tools/capture_screenshots.py            (all shots)
        python tools/capture_screenshots.py chat board (only some groups)
Groups: dashboard chat board lab kb reports log arch pdf
"""
import glob
import os
import sys

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "screenshots")
URL = "http://localhost:8501"
os.makedirs(OUT, exist_ok=True)

HIDE_CHROME = """
[data-testid="stToolbar"], [data-testid="stDecoration"], #MainMenu {visibility: hidden !important;}
"""


def settle(page, timeout=300_000, extra=2500):
    """Wait until Streamlit has finished running (no running indicator / spinner), then let charts paint."""
    page.wait_for_timeout(1000)
    page.wait_for_function("""() => {
        const run = document.querySelector('[data-testid="stStatusWidget"]');
        const spin = document.querySelector('[data-testid="stSpinner"]');
        return !run && !spin;
    }""", timeout=timeout)
    page.wait_for_timeout(extra)


def open_page(browser, nav_label=None):
    ctx = browser.new_context(viewport={"width": 1600, "height": 900}, device_scale_factor=2)
    page = ctx.new_page()
    page.goto(URL, wait_until="networkidle")
    page.wait_for_selector('[data-testid="stSidebar"]', timeout=60_000)
    page.add_style_tag(content=HIDE_CHROME)
    settle(page)
    if nav_label:
        page.locator('[data-testid="stSidebar"]').get_by_text(nav_label, exact=False).first.click()
        settle(page)
    return ctx, page


def shot(page, name, full=False):
    path = os.path.join(OUT, name)
    page.screenshot(path=path, full_page=full)
    print("saved", name)


def scroll_to(page, locator, block="start", offset=0):
    """Scroll element into view; positive offset leaves that many CSS px of context above it."""
    locator.evaluate(f"""el => {{
        el.scrollIntoView({{block: '{block}'}});
        let p = el.parentElement;
        while (p && !(p.scrollHeight > p.clientHeight && getComputedStyle(p).overflowY !== 'visible')) p = p.parentElement;
        (p || window).scrollBy(0, -{offset});
    }}""")
    page.wait_for_timeout(800)


def user_msg(page):
    return page.locator('[data-testid="stChatMessage"]').nth(-2)


def scroll_main(page, y):
    page.evaluate(f"""() => {{ const m = document.querySelector('[data-testid="stMain"]') ||
                                document.querySelector('section.main'); if (m) m.scrollTo(0, {y}); window.scrollTo(0, {y}); }}""")
    page.wait_for_timeout(800)


def full_page(page, name):
    """Streamlit scrolls inside a container, so grow the viewport to the content height first."""
    h = page.evaluate("""() => { const m = document.querySelector('[data-testid="stMain"]');
                                 return Math.max(document.body.scrollHeight, m ? m.scrollHeight : 0); }""")
    page.set_viewport_size({"width": 1600, "height": int(h) + 40})
    page.wait_for_timeout(2500)
    shot(page, name)
    page.set_viewport_size({"width": 1600, "height": 900})


def ask(page, question, timeout=300_000):
    box = page.locator('[data-testid="stChatInputTextArea"]')
    box.fill(question)
    box.press("Enter")
    page.get_by_text("Done in").last.wait_for(timeout=timeout)
    settle(page, timeout)


def answer_long(page):
    m = page.locator('[data-testid="stChatMessage"]').last
    return m.bounding_box()["height"] > 700


# ---------------------------------------------------------------------------------------------
def dashboard(b):
    ctx, p = open_page(b, "Executive Dashboard")
    p.wait_for_timeout(3000)
    shot(p, "01_dashboard.png")
    full_page(p, "01b_dashboard_full.png")
    ctx.close()


def chat(b):
    ctx, p = open_page(b)
    ask(p, "Give me an executive summary of our financial performance in 2025 vs 2024.")
    scroll_to(p, user_msg(p), offset=130)
    shot(p, "02_chat_financial.png")
    if answer_long(p):
        scroll_to(p, p.get_by_text("Tools called").last, "end")
        shot(p, "02_chat_financial_b.png")
    p.get_by_text("Tools called").last.click()
    p.wait_for_timeout(1500)
    scroll_to(p, p.get_by_text("Tools called").last, "start", offset=260)
    shot(p, "03_chat_tool_calls.png")
    ctx.close()


def chat2(b):
    for q, name in [("Which region is underperforming and why? What should we do?", "04_chat_region"),
                    ("What does our strategic plan say about digital health, and are we on track?", "05_chat_rag_strategy")]:
        for attempt in range(4):  # the local model's wording varies; keep a run that shows the real figures
            ctx, p = open_page(b)
            ask(p, q)
            txt = p.locator('[data-testid="stChatMessage"]').last.inner_text()
            ok = ("Asir" in txt) if name.startswith("04") else ("18." in txt and ".pdf" in txt)
            print(f"  attempt {attempt + 1}: {'ok' if ok else 'retry'}")
            if ok or attempt == 3:
                break
            ctx.close()
        scroll_to(p, user_msg(p), offset=130)
        shot(p, f"{name}.png")
        if answer_long(p):
            scroll_to(p, p.get_by_text("Tools called").last, "end")
            shot(p, f"{name}_b.png")
        if name.startswith("05"):  # show the retrieved document chunks with source file + page
            p.get_by_text("Tools called").last.click()
            p.wait_for_timeout(1500)
            chunk = p.locator('[data-testid="stCode"]', has_text="Strategic_Plan_2026_2030.pdf").first
            scroll_to(p, chunk, "start", offset=200)
            shot(p, f"{name}_sources.png")
        ctx.close()


def board(b):
    ctx, p = open_page(b)
    p.get_by_text("Executive Board mode").first.click()
    settle(p)
    ask(p, "Should we close the loss-making branches in Abha?")
    scroll_to(p, p.get_by_text("Executive Board opinions").last, offset=110)
    shot(p, "06_board_mode_advisors.png")
    # scroll to the CEO synthesis (Decision / Rationale / Risks / Next steps) below the advisor cards
    rat = p.locator('[data-testid="stChatMessage"]').last.locator('[data-testid="stMarkdownContainer"]',
                                                                   has_text="Rationale").last
    scroll_to(p, rat, "center")
    shot(p, "07_board_mode_decision.png")
    ctx.close()


def lab(b):
    ctx, p = open_page(b, "Decision Lab")
    p.get_by_role("button", name="Simulate").first.click()
    settle(p)
    scroll_to(p, p.get_by_text("Policy verdict").first, "center")
    shot(p, "08_decision_lab.png")
    ctx.close()


def kb(b):
    ctx, p = open_page(b, "Knowledge Base")
    inp = p.get_by_label("Search query")
    inp.fill("Saudization target")
    inp.press("Enter")
    settle(p)
    scroll_main(p, 0)
    shot(p, "09_knowledge_base.png")
    scroll_to(p, p.get_by_text("Test semantic search").first)
    shot(p, "09_knowledge_base_b.png")
    ctx.close()


def reports(b):
    ctx, p = open_page(b, "Reports")
    p.get_by_role("button", name="Generate board report").click()
    p.get_by_text("Created Board_Report").wait_for(timeout=120_000)
    settle(p)
    shot(p, "10_reports.png")
    ctx.close()


def pdf(_b=None):
    import pymupdf as fitz
    newest = max(glob.glob(os.path.join(ROOT, "reports", "*.pdf")), key=os.path.getmtime)
    doc = fitz.open(newest)
    for i, name in [(0, "10b_board_report_page1.png"), (1, "10c_board_report_page2.png")]:
        doc[i].get_pixmap(matrix=fitz.Matrix(2, 2)).save(os.path.join(OUT, name))
        print("saved", name, "from", os.path.basename(newest))


def log(b):
    ctx, p = open_page(b, "Decision Log")
    shot(p, "11_decision_log.png")
    ctx.close()


def arch(b):
    ctx, p = open_page(b, "System Architecture")
    p.wait_for_timeout(3000)
    full_page(p, "12_architecture.png")  # diagram + hardware table in one image
    hw = p.locator('[data-testid="stMain"]').get_by_text("Hardware", exact=False).first
    scroll_to(p, hw, "start", offset=120)
    shot(p, "12b_architecture_hardware.png")
    ctx.close()


GROUPS = {"dashboard": dashboard, "chat": chat, "chat2": chat2,"board": board, "lab": lab, "kb": kb, "reports": reports,
          "pdf": pdf, "log": log, "arch": arch}

if __name__ == "__main__":
    wanted = sys.argv[1:] or list(GROUPS)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        for g in wanted:
            print(f"== {g}")
            try:
                GROUPS[g](browser)
            except Exception as e:
                print(f"!! {g} failed: {type(e).__name__}: {e}")
        browser.close()
