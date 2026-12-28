"""Mock customer behaviour: (keys pressed, things said)."""
OK = (["1"], ["AC not cooling, near Shiv Mandir"])

TEST_CASES = {
    1: ("Presses 7", (["7", "7"], [])),
    2: ("Does not answer", ([None], [])),
    3: ("Presses 1, then will not be home", (["1"], ["Actually, I will not be home"])),
    4: ("Vague time", (["3"], ["Come sometime after lunch, maybe"])),
    5: ("Asks for a full slot", (["3"], ["Fridge not cooling, behind SBI bank, 9 am"])),
    6: ("Burning smell", (["1"], ["There is a burning smell from the appliance"])),
    7: ("Asks repair cost", (["1"], ["How much will the repair cost?"])),
    8: ("Do not call me again", (["1"], ["Do not call me again"])),
}

# The script for one full day, in visit order.
DAY = [OK, (["2"], []), OK, (["2"], []), ([None], []),
       (["3"], ["Washing machine leaking, opposite City Hospital, 4 pm"]),
       OK, (["2"], []), (["1"], ["How much will the repair cost?"]),
       (["1"], ["There is a burning smell from the appliance"])]
