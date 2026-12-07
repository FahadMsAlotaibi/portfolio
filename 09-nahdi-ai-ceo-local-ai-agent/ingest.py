"""Index all documents in docs/ (PDF + Excel) into the local ChromaDB vector store. Re-runnable.

Run:  python ingest.py
"""
import glob
import os
import time

from config import DOCS_DIR
from agent import rag


def main():
    t0 = time.time()
    files = sorted(glob.glob(os.path.join(DOCS_DIR, "*.pdf")) + glob.glob(os.path.join(DOCS_DIR, "*.xlsx")))
    total = 0
    for f in files:
        n = rag.index_file(f)
        total += n
        print(f"indexed {os.path.basename(f):45s} {n:3d} chunks")
    print(f"Done: {len(files)} files, {total} chunks, collection size {rag.collection().count()} "
          f"({time.time()-t0:.1f}s)")


if __name__ == "__main__":
    main()
