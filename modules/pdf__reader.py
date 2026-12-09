"""Read a PDF, shrink long text, and search it (simple keyword retrieval)."""
import math
import re
from collections import Counter

from pypdf import PdfReader

STOP = set("the a an and or of to in on for with is are was were be this that it as at by from "
           "what who how why when where which do does did can could about tell me please".split())


def extract_pages(file):
    """Return a list of (page_number, text) for pages that contain text."""
    reader = PdfReader(file)
    if reader.is_encrypted:
        reader.decrypt("")
    pages = []
    for number, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        if text:
            pages.append((number, text))
    return pages


def full_text(pages):
    return "\n\n".join(text for _, text in pages)


def condense(text, limit=12000, parts=6):
    """Keep a long document within the AI's limit by sampling evenly across it."""
    if len(text) <= limit:
        return text
    size = limit // parts
    step = (len(text) - size) // (parts - 1)
    return "\n...\n".join(text[i * step: i * step + size] for i in range(parts))


def make_chunks(pages, size=900, overlap=150):
    """Split pages into overlapping chunks: list of (page_number, chunk)."""
    chunks = []
    for number, text in pages:
        text = re.sub(r"\s+", " ", text)
        for start in range(0, len(text), size - overlap):
            piece = text[start:start + size].strip()
            if piece:
                chunks.append((number, piece))
    return chunks


def _words(text):
    return [w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP and len(w) > 1]


def search(chunks, query, k=4):
    """Return the k chunks that best match the question."""
    if not chunks:
        return []
    docs = [Counter(_words(c)) for _, c in chunks]
    total = len(docs)
    scores = []
    for doc in docs:
        score = 0.0
        for word in set(_words(query)):
            if word in doc:
                df = sum(1 for d in docs if word in d)
                score += (1 + math.log(doc[word])) * (math.log((total + 1) / df) + 1)
        scores.append(score)
    order = sorted(range(total), key=lambda i: scores[i], reverse=True)
    best = [chunks[i] for i in order[:k] if scores[i] > 0]
    return best or chunks[:k]
