"""Central configuration for Nahdi AI CEO (all paths are relative to the project folder)."""
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
DOCS_DIR = os.path.join(BASE_DIR, "docs")
REPORTS_DIR = os.path.join(BASE_DIR, "reports")
VECTOR_DIR = os.path.join(BASE_DIR, "vectorstore")
LOGS_DIR = os.path.join(BASE_DIR, "logs")
DB_PATH = os.path.join(DATA_DIR, "nahdi.db")

for _d in (DOCS_DIR, REPORTS_DIR, VECTOR_DIR, LOGS_DIR):
    os.makedirs(_d, exist_ok=True)

OLLAMA_HOST = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")
CHAT_MODEL = os.environ.get("NAHDI_CHAT_MODEL", "qwen2.5:7b")
EMBED_MODEL = os.environ.get("NAHDI_EMBED_MODEL", "nomic-embed-text")
NUM_CTX = 8192
COLLECTION = "nahdi_docs"

# The simulated dataset runs Jan-2023 .. Nov-2025. The agent treats the end of the
# latest data month as "today" so that expiry / "this month" questions are consistent.
AS_OF_DATE = "2025-11-30"
LATEST_MONTH = "2025-11"

COMPANY = "Nahdi Medical Company"
DISCLAIMER = ("Simulated dataset inspired by Nahdi's public business profile, "
              "for academic purposes only — not official company figures.")
COURSE = "MIS431 Selected Topics in MIS · King Saud University · Section 6959 · Group 8"
