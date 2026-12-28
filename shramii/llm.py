"""LangChain model calls with structured output. A rule fallback keeps tests runnable offline."""
import os
import re
from typing import Literal, Optional

from dotenv import load_dotenv
from pydantic import BaseModel, Field

load_dotenv()


class Reply(BaseModel):
    """What one customer reply means."""
    problem: Optional[str] = Field(None, description="Appliance problem, in English")
    landmark: Optional[str] = Field(None, description="Address landmark")
    slot: Optional[Literal["09-11", "11-13", "14-16", "16-18"]] = Field(
        None, description="Set ONLY if the customer gave a definite time. Never guess.")
    urgent: bool = Field(False, description="Fire, smoke, burning smell, electric shock or gas leak")
    unclear: bool = Field(False, description="Time or intent is vague")
    not_available: bool = Field(False, description="Customer says they will not be home")
    do_not_call: bool = False
    question: Optional[str] = Field(None, description="A question the customer asked")


PROMPT = ("You read one reply from a customer of a home appliance repair company. The reply may be in "
          "Hindi, Hinglish or English. Extract only what was said. Never invent a time.\n\nReply: {text}")

DANGER = r"burn|jal(ne|a)|smoke|dhua|spark|shock|current|fire|aag|gas leak"
DNC = r"do not call|don'?t call|call mat|phone mat|stop calling"


def model():
    name = os.getenv("LLM_MODEL", "").strip()
    if not name:
        return None
    from langchain.chat_models import init_chat_model
    return init_chat_model(name, temperature=0, timeout=30)


def _rules(text):
    t = text.lower()
    r = Reply()
    m = re.search(r"\b(\d{1,2})\s*(am|pm|baje|noon)", t)
    if m:
        h = int(m[1])
        h = h + 12 if h < 8 else h
        r.slot = "09-11" if h < 11 else "11-13" if h < 14 else "14-16" if h < 16 else "16-18"
    r.unclear = bool(re.search(r"maybe|sometime|after lunch|kabhi|shayad", t))
    r.not_available = bool(re.search(r"not be home|won'?t be home|ghar (par )?nahi", t))
    if "?" in t or t.startswith(("how", "what", "when", "kitna")):
        r.question = text
    elif not (r.unclear or r.not_available):
        parts = [p.strip() for p in text.split(",")]
        r.problem = parts[0]
        r.landmark = next((p for p in parts if re.search(r"near|behind|opposite|paas|peeche|saamne", p.lower())), None)
    return r


def understand(text):
    llm = model()
    r = llm.with_structured_output(Reply).invoke(PROMPT.format(text=text)) if llm else _rules(text)
    # Safety and consent must not depend on a model being right.
    r.urgent = r.urgent or bool(re.search(DANGER, text.lower()))
    r.do_not_call = r.do_not_call or bool(re.search(DNC, text.lower()))
    if r.unclear:
        r.slot = None
    return r
