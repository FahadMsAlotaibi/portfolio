"""Render build-evidence images (real command output as terminal-style PNGs) and code images.

Usage:  python tools/render_evidence.py
Outputs docs/screenshots/20_*.png ... 26_*.png and 30_*.png ... 33_*.png
"""
import os
import sqlite3
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont
from pygments import highlight
from pygments.formatters import ImageFormatter
from pygments.lexers import PythonLexer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "screenshots")
PY = os.path.join(ROOT, ".venv", "Scripts", "python.exe")
OLLAMA = "ollama"
_local = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "Ollama", "ollama.exe")
if os.path.exists(_local):
    OLLAMA = _local
FONT = "C:/Windows/Fonts/consola.ttf"
FONT_B = "C:/Windows/Fonts/consolab.ttf"
SCALE = 2  # render at 2x for sharpness


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=ROOT)
    return (r.stdout + r.stderr).rstrip("\n")


# ----------------------------------------------------------------------------- terminal renderer
def terminal(name, title, blocks):
    """blocks: list of (prompt_cmd, output_text). Draws a dark terminal window."""
    fs = 15 * SCALE
    font, bold = ImageFont.truetype(FONT, fs), ImageFont.truetype(FONT_B, fs)
    lines = []
    for cmd, out in blocks:
        if cmd is not None:
            lines.append(("prompt", cmd))
        for l in out.splitlines():
            lines.append(("out", l.expandtabs(4)))
        lines.append(("out", ""))
    while lines and lines[-1] == ("out", ""):
        lines.pop()
    cw = font.getlength("M")
    lh = int(fs * 1.45)
    pad, bar = 28 * SCALE, 40 * SCALE
    prompt = "PS C:\\nahdi-ai-ceo> "
    width_chars = max(len(prompt + t) if k == "prompt" else len(t) for k, t in lines)
    W = int(max(width_chars * cw + 2 * pad, 900 * SCALE))
    H = bar + pad * 2 + lh * len(lines)
    img = Image.new("RGB", (W, H), "#0d1117")
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, bar], fill="#21262d")
    for i, c in enumerate(["#ff5f56", "#ffbd2e", "#27c93f"]):
        cx, cy, r = pad + i * 22 * SCALE, bar // 2, 6 * SCALE
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=c)
    tf = ImageFont.truetype(FONT, 13 * SCALE)
    d.text((W / 2, bar / 2), title, font=tf, fill="#8b949e", anchor="mm")
    y = bar + pad
    for kind, text in lines:
        if kind == "prompt":
            d.text((pad, y), prompt, font=font, fill="#3fb950")
            d.text((pad + font.getlength(prompt), y), text, font=bold, fill="#e6edf3")
        else:
            d.text((pad, y), text, font=font, fill="#c9d1d9")
        y += lh
    img.save(os.path.join(OUT, name))
    print("saved", name, img.size)


def ev_ollama():
    terminal("20_terminal_ollama_list.png", "Windows PowerShell — ollama list", [("ollama list", run([OLLAMA, "list"]))])
    # make sure the chat model is loaded in VRAM, then show it
    import ollama
    ollama.Client().generate(model="qwen2.5:7b", prompt="Say OK.", keep_alive="30m", options={"num_ctx": 8192})
    terminal("21_terminal_ollama_ps.png", "Windows PowerShell — ollama ps", [("ollama ps", run([OLLAMA, "ps"]))])


def ev_gpu():
    # keep the GPU table; in the process table keep only Ollama's processes (hide the user's other desktop apps)
    out, keep, in_proc = [], [], False
    for l in run(["nvidia-smi"]).splitlines():
        if "Processes:" in l:
            in_proc = True
        if in_proc and l.startswith("|") and "N/A" in l and "ollama" not in l.lower():
            continue
        out.append(l)
    terminal("22_terminal_nvidia_smi.png", "Windows PowerShell — nvidia-smi (process list filtered to Ollama)",
             [("nvidia-smi", "\n".join(out))])


def ev_python():
    keep = {"ollama", "streamlit", "chromadb", "plotly", "reportlab", "pandas"}
    pl = run([PY, "-m", "pip", "list", "--disable-pip-version-check"]).splitlines()
    rows = pl[:2] + [l for l in pl[2:] if l.split() and l.split()[0].lower() in keep]
    terminal("23_terminal_python_env.png", "Windows PowerShell — Python environment (.venv)", [
        (".venv\\Scripts\\python --version", run([PY, "--version"])),
        ("pip list   # filtered to: ollama streamlit chromadb plotly reportlab pandas", "\n".join(rows)),
    ])


SKIP_DIRS = {".venv", "__pycache__", "logs", ".git", "screenshots", "node_modules"}


def tree(path, prefix=""):
    out = []
    entries = sorted(os.listdir(path), key=lambda e: (not os.path.isdir(os.path.join(path, e)), e.lower()))
    entries = [e for e in entries if e not in SKIP_DIRS and not e.endswith(".pyc")]
    rel = os.path.relpath(path, ROOT).replace("\\", "/")
    if rel == "reports":  # many generated PDFs: summarise
        pdfs = [e for e in entries if e.endswith(".pdf")]
        entries = [e for e in entries if not e.endswith(".pdf")] + ([f"Board_Report_*.pdf  ({len(pdfs)} files)"] if pdfs else [])
    for i, e in enumerate(entries):
        last = i == len(entries) - 1
        full = os.path.join(path, e)
        isdir = os.path.isdir(full)
        out.append(prefix + ("└── " if last else "├── ") + e + ("/" if isdir else ""))
        if isdir and rel != "vectorstore" and os.path.relpath(full, ROOT).replace("\\", "/") != "vectorstore" \
                and not e.startswith("charts_"):
            out += tree(full, prefix + ("    " if last else "│   "))
    return out


def ev_tree():
    lines = ["nahdi-ai-ceo/"] + tree(ROOT)
    lines = [l + "   (ChromaDB files)" if l.rstrip().endswith("vectorstore/") else l for l in lines]
    terminal("24_project_tree.png", "Project structure (excluding .venv, __pycache__, logs, vector-store internals)",
             [("tree nahdi-ai-ceo", "\n".join(lines))])


def ev_db():
    con = sqlite3.connect(os.path.join(ROOT, "data", "nahdi.db"))
    tables = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
    views = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='view' ORDER BY name")]
    t = [f"{'table':<22}{'rows':>8}", "-" * 30]
    for n in tables:
        t.append(f"{n:<22}{con.execute(f'SELECT COUNT(*) FROM {n}').fetchone()[0]:>8,}")
    for n in views:
        t.append(f"{n + ' (view)':<22}{con.execute(f'SELECT COUNT(*) FROM {n}').fetchone()[0]:>8,}")
    cur = con.execute("SELECT * FROM monthly_sales LIMIT 3")
    cols = [c[0] for c in cur.description]
    rows = [[str(v) for v in r] for r in cur.fetchall()]
    w = [max(len(c), *(len(r[i]) for r in rows)) for i, c in enumerate(cols)]
    s = [" | ".join(c.ljust(w[i]) for i, c in enumerate(cols)), "-+-".join("-" * x for x in w)]
    s += [" | ".join(v.ljust(w[i]) for i, v in enumerate(r)) for r in rows]
    con.close()
    terminal("25_database_tables.png", "SQLite — data/nahdi.db", [
        ("python -c \"row counts of every table in data/nahdi.db\"", "\n".join(t)),
        ("sqlite3 data/nahdi.db \"SELECT * FROM monthly_sales LIMIT 3\"", "\n".join(s)),
    ])


def ev_docs():
    d = os.path.join(ROOT, "docs")
    files = sorted(f for f in os.listdir(d) if os.path.isfile(os.path.join(d, f)) and not f.endswith(".md"))
    t = [f"{'file':<36}{'size':>10}", "-" * 46]
    for f in files:
        t.append(f"{f:<36}{os.path.getsize(os.path.join(d, f)) / 1024:>8.1f} KB")
    sys.path.insert(0, ROOT)
    from agent import rag
    counts = rag.indexed_documents()
    c = [f"{'document':<36}{'chunks':>8}", "-" * 44] + [f"{k:<36}{v:>8}" for k, v in counts.items()]
    c += ["-" * 44, f"{'TOTAL chunks in ChromaDB':<36}{rag.collection().count():>8}"]
    terminal("26_documents_indexed.png", "Knowledge base — docs/ and ChromaDB (nomic-embed-text)", [
        ("Get-ChildItem docs -File", "\n".join(t)),
        ("python -c \"chunks per document in vectorstore/\"", "\n".join(c)),
    ])


# ----------------------------------------------------------------------------- code images
def code(name, rel, start, end):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
        src = "".join(fh.readlines()[start - 1:end])
    fmt = ImageFormatter(style="one-dark", font_name="Consolas", font_size=16 * SCALE, line_numbers=True,
                         line_number_start=start, line_pad=6 * SCALE, image_pad=20 * SCALE,
                         line_number_bg="#21252b", line_number_fg="#636d83", line_number_pad=10 * SCALE)
    with open(os.path.join(OUT, name), "wb") as fh:
        fh.write(highlight(src, PythonLexer(), fmt))
    print("saved", name, f"({rel}:{start}-{end})")


def find_line(rel, marker):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
        for i, l in enumerate(fh, 1):
            if marker in l:
                return i
    raise ValueError(marker)


def ev_code():
    p = find_line("agent/core.py", "CEO_PROMPT = ")
    code("30_code_system_prompt.png", "agent/core.py", p, find_line("agent/core.py", "ADVISORS = {") - 2)
    t = find_line("agent/tools.py", "TOOLS = {")
    code("31_code_tools_list.png", "agent/tools.py", t, t + 44)
    loop = find_line("agent/core.py", "def _tool_loop")
    code("32_code_agent_loop.png", "agent/core.py", loop, loop + 46)
    code("33_code_rag.png", "agent/rag.py", find_line("agent/rag.py", "def extract_pages"),
         find_line("agent/rag.py", "def indexed_documents") - 3)


STEPS = {"ollama": ev_ollama, "gpu": ev_gpu, "python": ev_python, "tree": ev_tree, "db": ev_db, "docs": ev_docs,
         "code": ev_code}

if __name__ == "__main__":
    for f in [STEPS[a] for a in sys.argv[1:]] or STEPS.values():
        try:
            f()
        except Exception as e:
            print(f"!! {f.__name__} failed: {type(e).__name__}: {e}")
