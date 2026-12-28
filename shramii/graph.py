"""The three agents as one LangGraph: call -> detail -> decide, with a human handoff."""
from typing import Optional, TypedDict

from langgraph.graph import END, START, StateGraph

from . import db, rag
from .llm import understand

PROMPT_CALL = "Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule."
SAY = {"1": "Thank you, your visit is confirmed.", "2": "Your visit is cancelled.",
       "3": "Sure, let us find another time.", "wrong": "Sorry, that is not a valid key.",
       "no_answer": "No answer. A person will follow up."}


class State(TypedDict, total=False):
    visit_id: int
    name: str
    booked_slot: str
    keys: list          # keys the customer presses; None means no answer
    replies: list       # free text the customer says
    choice: str         # 1 / 2 / 3 / wrong / no_answer
    details: dict
    handoff: Optional[str]
    urgent: bool
    do_not_call: bool
    said: list
    outcome: str


def call_agent(s: State):
    said, choice = [f"Agent: {PROMPT_CALL}"], "no_answer"
    keys = s.get("keys") or [None]
    for key in keys[:2]:                       # one retry after a wrong key
        choice = "no_answer" if key is None else key if key in ("1", "2", "3") else "wrong"
        with db.connect() as c:
            c.execute("INSERT INTO call_responses(visit_id, response) VALUES (%s,%s)",
                      (s["visit_id"], "no_answer" if key is None else key))
        said += [f"{s['name']}: {key or '(no answer)'}", f"Agent: {SAY[choice]}"]
        if choice != "wrong":
            break
    reason = {"wrong": "Pressed a wrong key twice", "no_answer": "Did not answer the call"}.get(choice)
    return {"choice": choice, "said": said, "handoff": reason}


def detail_agent(s: State):
    said, details = list(s["said"]), {}
    handoff, urgent, dnc = None, False, False
    said.append("Agent: Tell me the problem, a landmark and a time you prefer.")
    for text in s.get("replies") or []:
        r = understand(text)
        said.append(f"{s['name']}: {text}")
        db.log("extractions", {"visit_id": s["visit_id"], "input": text, "json": r.model_dump()})
        details.update({k: v for k, v in r.model_dump(include={"problem", "landmark", "slot"}).items() if v})
        if r.question:
            a = rag.answer(r.question)
            said.append(f"Agent: {a or 'I do not know that. A person will call you.'}")
            if not a:
                handoff = f"Question not in FAQ: {r.question}"
        if r.unclear:
            handoff = "Preferred time is unclear"
        if r.not_available:
            handoff = "Confirmed, then said they will not be home"
        if r.urgent:
            urgent, handoff = True, "URGENT safety risk reported"
            said.append("Agent: Please switch off the appliance and stay away. A person will call you now.")
        if r.do_not_call:
            dnc, handoff = True, "Asked not to be called again"
            said.append("Agent: Understood. We will not call you again.")
        if urgent or dnc:
            break
    return {"details": details, "handoff": handoff, "urgent": urgent, "do_not_call": dnc, "said": said}


def decision_agent(s: State):
    vid, slot, choice = s["visit_id"], (s.get("details") or {}).get("slot"), s["choice"]
    wanted = slot or s["booked_slot"]
    with db.connect() as c:
        if s.get("do_not_call"):
            c.execute("UPDATE customers SET do_not_call = TRUE WHERE id = "
                      "(SELECT customer_id FROM visits WHERE id = %s)", (vid,))
    if choice == "2":
        status, outcome = "cancelled", "Cancelled by customer, slot is free for the waiting list"
    elif s.get("handoff"):
        got = db.book(vid, s["booked_slot"], "held", f"Held for human review: {s['handoff']}")
        status, outcome = "needs_human", f"Human: {s['handoff']} (slot {got} held)"
    elif choice == "3" and not slot:
        got = db.book(vid, s["booked_slot"], "held", "Wants a new time but gave none")
        status, outcome = "needs_human", "Human: wants a new time but gave none"
    else:
        reason = "Customer confirmed" if wanted == s["booked_slot"] else f"Customer asked for {wanted}"
        got = db.book(vid, wanted, "confirmed", reason)
        if got != wanted:
            with db.connect() as c:
                why = f"{wanted} is full; {got} offered, waiting for customer to agree"
                c.execute("UPDATE final_schedule SET state='offered', reason=%s WHERE visit_id=%s", (why, vid))
            status, outcome = "needs_human", why
        else:
            status, outcome = "confirmed", f"{reason}, booked {got}"
    with db.connect() as c:
        c.execute("UPDATE visits SET status=%s WHERE id=%s", (status, vid))
    db.log("transcripts", {"visit_id": vid, "name": s["name"], "lines": s["said"]})
    db.log("decisions", {"visit_id": vid, "name": s["name"], "status": status, "reason": outcome,
                         "to_human": status == "needs_human", "urgent": bool(s.get("urgent"))})
    return {"outcome": outcome}


def human_handoff(s: State):
    """Puts the case in the human queue. Urgent cases are marked for an immediate call."""
    tag = "URGENT" if s.get("urgent") else "review"
    return {"said": s["said"] + [f"[Sent to human: {tag}] {s['handoff']}"]}


def after_call(s):
    if s["choice"] in ("1", "3"):
        return "detail"
    return "human" if s.get("handoff") else "decide"


def after_detail(s):
    return "human" if s.get("handoff") else "decide"


g = StateGraph(State)
g.add_node("call", call_agent)
g.add_node("detail", detail_agent)
g.add_node("human", human_handoff)
g.add_node("decide", decision_agent)
g.add_edge(START, "call")
g.add_conditional_edges("call", after_call, ["detail", "human", "decide"])
g.add_conditional_edges("detail", after_detail, ["human", "decide"])
g.add_edge("human", "decide")
g.add_edge("decide", END)
visit_graph = g.compile()


def fill_waiting_list():
    """After all calls, give free technician time to waiting customers."""
    filled = []
    with db.connect() as c:
        waiting = c.execute("SELECT w.id, w.customer_id, w.preferred_slot, c.name FROM waiting_list w "
                            "JOIN customers c ON c.id = w.customer_id WHERE NOT w.filled ORDER BY w.id").fetchall()
        for wid, cid, slot, name in waiting:
            used = c.execute("SELECT count(*) FROM final_schedule WHERE slot=%s", (slot,)).fetchone()[0]
            if used >= c.execute("SELECT count(*) FROM technicians").fetchone()[0]:
                continue
            vid = c.execute("INSERT INTO visits(customer_id, slot, status) VALUES (%s,%s,'from_waiting_list') "
                            "RETURNING id", (cid, slot)).fetchone()[0]
            reason = "Filled a free slot from the waiting list (in waiting order); confirm by phone"
            db.book(vid, slot, "offered", reason)
            c.execute("UPDATE waiting_list SET filled=TRUE WHERE id=%s", (wid,))
            db.log("decisions", {"visit_id": vid, "name": name, "status": "offered", "reason": reason,
                                 "to_human": False, "urgent": False})
            filled.append((name, slot))
    return filled
