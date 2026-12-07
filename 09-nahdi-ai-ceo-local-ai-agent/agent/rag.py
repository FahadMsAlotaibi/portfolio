"""Local RAG: ChromaDB (persistent) + Ollama nomic-embed-text embeddings."""
import os
import re

import chromadb
import ollama
from chromadb.config import Settings

from config import VECTOR_DIR, EMBED_MODEL, COLLECTION, OLLAMA_HOST

_client = None
_ollama = None

CHUNK = 800
OVERLAP = 150


def ollama_client():
    global _ollama
    if _ollama is None:
        _ollama = ollama.Client(host=OLLAMA_HOST)
    return _ollama


def collection():
    global _client
    if _client is None:
        _client = chromadb.PersistentClient(path=VECTOR_DIR, settings=Settings(anonymized_telemetry=False))
    return _client.get_or_create_collection(COLLECTION, metadata={"hnsw:space": "cosine"})


def embed(texts, kind="document"):
    prefix = "search_document: " if kind == "document" else "search_query: "
    out = []
    for i in range(0, len(texts), 32):
        batch = [prefix + t for t in texts[i:i + 32]]
        out.extend(ollama_client().embed(model=EMBED_MODEL, input=batch)["embeddings"])
    return out


def chunk_text(text, size=CHUNK, overlap=OVERLAP):
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    if len(text) <= size:
        return [text] if text else []
    chunks, start = [], 0
    while start < len(text):
        end = min(len(text), start + size)
        if end < len(text):  # try to break on a sentence / line boundary
            cut = max(text.rfind("\n", start + size // 2, end), text.rfind(". ", start + size // 2, end))
            if cut > 0:
                end = cut + 1
        chunks.append(text[start:end].strip())
        if end >= len(text):
            break
        start = max(end - overlap, start + 1)
    return [c for c in chunks if len(c) > 40]


def extract_pages(path):
    """Return list of (page_label, text)."""
    ext = os.path.splitext(path)[1].lower()
    if ext == ".pdf":
        from pypdf import PdfReader
        reader = PdfReader(path)
        return [(str(i + 1), (p.extract_text() or "")) for i, p in enumerate(reader.pages)]
    if ext in (".xlsx", ".xls"):
        import pandas as pd
        pages = []
        for sheet, df in pd.read_excel(path, sheet_name=None).items():
            df = df.fillna("")
            lines = [f"Sheet '{sheet}' columns: " + ", ".join(map(str, df.columns))]
            for _, row in df.iterrows():
                lines.append(" | ".join(f"{c}: {v}" for c, v in row.items() if str(v) != ""))
            pages.append((f"sheet:{sheet}", "\n".join(lines)))
        return pages
    if ext in (".txt", ".md"):
        with open(path, encoding="utf-8", errors="ignore") as f:
            return [("1", f.read())]
    raise ValueError(f"Unsupported file type: {ext}")


def index_file(path):
    """(Re)index one file. Safe to call repeatedly: old chunks of the file are removed first."""
    name = os.path.basename(path)
    col = collection()
    col.delete(where={"source": name})
    ids, docs, metas = [], [], []
    for page, text in extract_pages(path):
        for j, ch in enumerate(chunk_text(text)):
            ids.append(f"{name}::p{page}::c{j}")
            docs.append(ch)
            metas.append({"source": name, "page": page})
    if docs:
        col.add(ids=ids, documents=docs, metadatas=metas, embeddings=embed(docs, "document"))
    return len(docs)


def search(query, k=4):
    col = collection()
    if col.count() == 0:
        return []
    res = col.query(query_embeddings=embed([query], "query"), n_results=k)
    hits = []
    for doc, meta, dist in zip(res["documents"][0], res["metadatas"][0], res["distances"][0]):
        hits.append({"source": meta.get("source"), "page": meta.get("page"), "score": round(1 - dist, 3), "text": doc})
    return hits


def indexed_documents():
    col = collection()
    if col.count() == 0:
        return {}
    metas = col.get(include=["metadatas"])["metadatas"]
    counts = {}
    for m in metas:
        counts[m["source"]] = counts.get(m["source"], 0) + 1
    return dict(sorted(counts.items()))
