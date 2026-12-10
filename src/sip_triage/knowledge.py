"""Tiny local knowledge base: short notes in knowledge/*.md, picked by keyword overlap.

Each note's first line is 'keywords: a, b, c'. A note scores one point per keyword
it shares with the findings, and needs at least MIN_SCORE points to be used (one
shared word is usually a coincidence). This is deliberately simple (no embeddings, no vector
store) so every step is easy to follow; see the README for what a bigger version
would do.
"""

from pathlib import Path

KNOWLEDGE_DIR = Path(__file__).resolve().parents[2] / "knowledge"
MIN_SCORE = 2


def load_notes(directory: Path = KNOWLEDGE_DIR) -> list[dict]:
    notes = []
    for path in sorted(directory.glob("*.md")):
        first, _, body = path.read_text(encoding="utf-8").partition("\n")
        keywords = set()
        if first.lower().startswith("keywords:"):
            keywords = {k.strip().lower() for k in first.split(":", 1)[1].split(",") if k.strip()}
        else:
            body = first + "\n" + body
        notes.append({"name": path.stem, "keywords": keywords, "text": body.strip()})
    return notes


def retrieve(findings: list[dict], notes: list[dict], top_k: int = 3) -> list[dict]:
    query = {k.lower() for f in findings for k in f.get("keywords", [])}
    scored = []
    for note in notes:
        score = len(query & note["keywords"])
        if score >= MIN_SCORE:
            scored.append((score, note["name"], note))
    scored.sort(key=lambda t: (-t[0], t[1]))
    return [{"name": n["name"], "score": s, "text": n["text"]} for s, _, n in scored[:top_k]]
