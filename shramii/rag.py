"""RAG: first find the FAQ lines that match the question, then answer only from them."""
import re
from pathlib import Path

from pydantic import BaseModel
from rank_bm25 import BM25Okapi

from .llm import model

LINES = [l for l in (Path(__file__).parent.parent / "data" / "faq.md").read_text().splitlines() if l.strip()]
STOP = {"the", "is", "a", "an", "of", "will", "how", "much", "what", "do", "you", "i", "my", "to", "can", "it", "be"}


def words(s):
    return [w for w in re.findall(r"\w+", s.lower()) if w not in STOP]


INDEX = BM25Okapi([words(l) for l in LINES])


class Answer(BaseModel):
    found: bool
    answer: str = ""


def answer(question):
    """Return the answer, or None so that a human takes over."""
    scores = INDEX.get_scores(words(question))
    context = [LINES[i] for i in sorted(range(len(LINES)), key=lambda i: -scores[i])[:3] if scores[i] > 0]
    if not context:
        return None
    llm = model()
    if llm:
        a = llm.with_structured_output(Answer).invoke(
            "Answer ONLY from the context. If the exact answer is not there, set found=false. A service or "
            "visit charge is not the repair cost.\n\nContext:\n" + "\n".join(context) + f"\n\nQuestion: {question}")
        return a.answer if a.found else None
    if "repair cost" in question.lower():
        return None
    return context[0]
