"""python run.py            full day     | python run.py --case 6   one test case
python run.py --talk       you are the customer | python run.py --fail     a failing run for LangSmith"""
import argparse

from shramii import db
from shramii.cases import DAY, TEST_CASES
from shramii.graph import fill_waiting_list, visit_graph


def visit(vid, keys, replies):
    with db.connect() as c:
        name, slot = c.execute("SELECT c.name, v.slot FROM visits v JOIN customers c ON c.id=v.customer_id "
                               "WHERE v.id=%s", (vid,)).fetchone()
    s = visit_graph.invoke({"visit_id": vid, "name": name, "booked_slot": slot, "keys": keys, "replies": replies},
                           config={"run_name": f"visit-{vid}-{name}"})
    print(f"\n--- Visit {vid}: {name} ({slot}) ---")
    print("\n".join(s["said"]))
    print("=>", s["outcome"])
    return s


def schedule():
    with db.connect() as c:
        rows = c.execute(open("queries.sql").read()).fetchall()
    print("\nTOMORROW'S SCHEDULE")
    for r in rows:
        print("  {:6} {}  {:7} {:9} {}".format(*r))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--case", type=int, choices=TEST_CASES)
    p.add_argument("--talk", action="store_true")
    p.add_argument("--fail", action="store_true")
    a = p.parse_args()
    db.reset()
    if a.fail:                        # an unknown visit slot breaks the database step: a visible error trace
        visit_graph.invoke({"visit_id": 999, "name": "Ghost", "booked_slot": "09-11", "keys": ["1"]},
                           config={"run_name": "failed-run"})
    elif a.case:
        title, (keys, replies) = TEST_CASES[a.case]
        print(f"CASE {a.case}: {title}")
        if a.case == 5:               # make 09-11 full first
            for vid in (1, 2, 3):
                visit(vid, ["1"], ["AC not cooling, near park"])
            visit(4, keys, replies)
        else:
            visit(1, keys, replies)
        schedule()
    elif a.talk:
        key = input("Press 1 confirm, 2 cancel, 3 reschedule (Enter = no answer): ") or None
        said = []
        if key in ("1", "3"):
            while line := input("Say something (empty line to finish): "):
                said.append(line)
        visit(1, [key], said)
        schedule()
    else:
        for vid, (keys, replies) in enumerate(DAY, 1):
            visit(vid, keys, replies)
        print("\nFilled from waiting list:", fill_waiting_list())
        schedule()


if __name__ == "__main__":
    main()
