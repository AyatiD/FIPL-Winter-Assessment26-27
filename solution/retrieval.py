import re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .data_loader import (
    ROOT, load_past_tickets, load_module_notes, ticket_text, extract_error_codes,
)

DEFAULT_TICKETS = ROOT / "data" / "tickets" / "past_tickets.json"
CODE_BONUS = 0.5


def chunk_note(text):
    """Split a module note into paragraphs; each '- ' bullet becomes its own chunk."""
    chunks = []
    for para in re.split(r"\n\s*\n", text):
        lines = [l.strip() for l in para.strip().splitlines() if l.strip()]
        if not lines:
            continue
        if any(l.startswith("- ") for l in lines):
            for l in lines:
                if l.startswith("- "):
                    chunks.append(l[2:])
        else:
            chunks.append(" ".join(lines))
    return chunks


class Retriever:
    def __init__(self, tickets, notes):
        self.docs = []
        for t in tickets:
            text = " ".join(
                x for x in [
                    t.get("subject"), t.get("description"), t.get("attachments_text"),
                    t.get("root_cause"), t.get("solution"),
                ] if x
            )
            codes = set(t.get("error_codes") or []) | set(extract_error_codes(text))
            self.docs.append({
                "id": t["ticket_id"], "source_type": "ticket",
                "module": t.get("module"), "text": text, "codes": codes,
            })
        for n in notes:
            for c in chunk_note(n["text"]):
                self.docs.append({
                    "id": n["id"], "source_type": "module_note",
                    "module": n["module"], "text": c,
                    "codes": set(extract_error_codes(c)),
                })
        self.vectorizer = TfidfVectorizer(
            lowercase=True, stop_words="english", ngram_range=(1, 2), sublinear_tf=True
        )
        self.matrix = self.vectorizer.fit_transform([d["text"] for d in self.docs])

    def search(self, query, k=5):
        qcodes = set(extract_error_codes(query))
        sims = cosine_similarity(self.vectorizer.transform([query]), self.matrix)[0]
        best = {}
        for d, s in zip(self.docs, sims):
            bonus = CODE_BONUS if qcodes & d["codes"] else 0.0
            score = float(s) + bonus
            if d["id"] not in best or score > best[d["id"]]["score"]:
                best[d["id"]] = {
                    "id": d["id"], "source_type": d["source_type"],
                    "module": d["module"], "score": score, "tfidf": float(s),
                    "code_match": bool(bonus), "text": d["text"],
                }
        return sorted(best.values(), key=lambda r: r["score"], reverse=True)[:k]


def build_retriever(tickets_path=None):
    tickets = load_past_tickets(tickets_path or DEFAULT_TICKETS)
    return Retriever(tickets, load_module_notes())