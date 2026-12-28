import os

os.environ.update(LLM_MODEL="", MONGO_URL="mock", LANGSMITH_TRACING="false")

import pytest

from run import visit
from shramii import db
from shramii.cases import DAY, TEST_CASES
from shramii.graph import fill_waiting_list

EXPECT = {1: "wrong key", 2: "Did not answer", 3: "will not be home", 4: "unclear",
          5: "09-11 is full", 6: "URGENT", 7: "not in FAQ", 8: "not to be called"}


@pytest.mark.parametrize("n", TEST_CASES)
def test_case(n):
    db.reset()
    if n == 5:
        for vid in (1, 2, 3):
            visit(vid, ["1"], ["AC not cooling, near park"])
    s = visit(4 if n == 5 else 1, *TEST_CASES[n][1])
    assert EXPECT[n] in s["outcome"]


def test_full_day_has_no_double_booking():
    db.reset()
    for vid, (keys, replies) in enumerate(DAY, 1):
        visit(vid, keys, replies)
    assert fill_waiting_list()
    with db.connect() as c:
        assert not c.execute("SELECT 1 FROM final_schedule GROUP BY technician_id, slot HAVING count(*) > 1").fetchall()
