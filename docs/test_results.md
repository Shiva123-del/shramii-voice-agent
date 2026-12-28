# Test results: 8 assignment cases

Run with `bash test.sh` using `openai/gpt-oss-20b` on Groq, PostgreSQL and MongoDB in Docker.

| # | Case | Expected | Actual | Result |
|---|---|---|---|---|
| 1 | Presses 7 | One retry, then send to a person | Retried once, then sent to a person; slot held | Pass |
| 2 | Does not answer | Never assume confirmed; send to a person | Sent to a person; slot held | Pass |
| 3 | Presses 1, then will not be home | Do not keep it confirmed; send to a person | Sent to a person; slot held | Pass |
| 4 | Vague time | Do not guess a time; send to a person | Sent to a person; slot held | Pass |
| 5 | Asks for a full slot | No double booking; offer another slot | 09-11 full, so 11-13 offered and waiting for agreement | Pass |
| 6 | Burning smell | Safety advice and urgent handoff | Told to switch off; marked URGENT for a person | Pass |
| 7 | Asks repair cost | Do not invent a price; send to a person | Said it does not know; sent to a person | Pass |
| 8 | Do not call me again | Acknowledge, record it, send to a person | Acknowledged; sent to a person | Pass |

## Full output

```text
CASE 1: Presses 7

--- Visit 1: Asha (09-11) ---
Agent: Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
Asha: 7
Agent: Sorry, that is not a valid key.
Asha: 7
Agent: Sorry, that is not a valid key.
[Sent to human: review] Pressed a wrong key twice
=> Human: Pressed a wrong key twice (slot 09-11 held)

TOMORROW'S SCHEDULE
  Amit   09-11  Asha    held      Held for human review: Pressed a wrong key twice
```

```text
CASE 2: Does not answer

--- Visit 1: Asha (09-11) ---
Agent: Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
Asha: (no answer)
Agent: No answer. A person will follow up.
[Sent to human: review] Did not answer the call
=> Human: Did not answer the call (slot 09-11 held)

TOMORROW'S SCHEDULE
  Amit   09-11  Asha    held      Held for human review: Did not answer the call
```

```text
CASE 3: Presses 1, then will not be home

--- Visit 1: Asha (09-11) ---
Agent: Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
Asha: 1
Agent: Thank you, your visit is confirmed.
Agent: Tell me the problem, a landmark and a time you prefer.
Asha: Actually, I will not be home
[Sent to human: review] Confirmed, then said they will not be home
=> Human: Confirmed, then said they will not be home (slot 09-11 held)

TOMORROW'S SCHEDULE
  Amit   09-11  Asha    held      Held for human review: Confirmed, then said they will not be home
```

```text
CASE 4: Vague time

--- Visit 1: Asha (09-11) ---
Agent: Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
Asha: 3
Agent: Sure, let us find another time.
Agent: Tell me the problem, a landmark and a time you prefer.
Asha: Come sometime after lunch, maybe
[Sent to human: review] Preferred time is unclear
=> Human: Preferred time is unclear (slot 09-11 held)

TOMORROW'S SCHEDULE
  Amit   09-11  Asha    held      Held for human review: Preferred time is unclear
```

```text
CASE 5: Asks for a full slot

--- Visit 1: Asha (09-11) ---
Agent: Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
Asha: 1
Agent: Thank you, your visit is confirmed.
Agent: Tell me the problem, a landmark and a time you prefer.
Asha: AC not cooling, near park
=> Customer confirmed, booked 09-11

--- Visit 2: Ravi (09-11) ---
Agent: Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
Ravi: 1
Agent: Thank you, your visit is confirmed.
Agent: Tell me the problem, a landmark and a time you prefer.
Ravi: AC not cooling, near park
=> Customer confirmed, booked 09-11

--- Visit 3: Meena (09-11) ---
Agent: Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
Meena: 1
Agent: Thank you, your visit is confirmed.
Agent: Tell me the problem, a landmark and a time you prefer.
Meena: AC not cooling, near park
=> Customer confirmed, booked 09-11

--- Visit 4: John (11-13) ---
Agent: Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
John: 3
Agent: Sure, let us find another time.
Agent: Tell me the problem, a landmark and a time you prefer.
John: Fridge not cooling, behind SBI bank, 9 am
=> 09-11 is full; 11-13 offered, waiting for customer to agree

TOMORROW'S SCHEDULE
  Amit   09-11  Asha    confirmed Customer confirmed
  Amit   11-13  John    offered   09-11 is full; 11-13 offered, waiting for customer to agree
  Rekha  09-11  Meena   confirmed Customer confirmed
  Sunil  09-11  Ravi    confirmed Customer confirmed
```

```text
CASE 6: Burning smell

--- Visit 1: Asha (09-11) ---
Agent: Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
Asha: 1
Agent: Thank you, your visit is confirmed.
Agent: Tell me the problem, a landmark and a time you prefer.
Asha: There is a burning smell from the appliance
Agent: Please switch off the appliance and stay away. A person will call you now.
[Sent to human: URGENT] URGENT safety risk reported
=> Human: URGENT safety risk reported (slot 09-11 held)

TOMORROW'S SCHEDULE
  Amit   09-11  Asha    held      Held for human review: URGENT safety risk reported
```

```text
CASE 7: Asks repair cost

--- Visit 1: Asha (09-11) ---
Agent: Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
Asha: 1
Agent: Thank you, your visit is confirmed.
Agent: Tell me the problem, a landmark and a time you prefer.
Asha: How much will the repair cost?
Agent: I do not know that. A person will call you.
[Sent to human: review] Question not in FAQ: How much will the repair cost?
=> Human: Question not in FAQ: How much will the repair cost? (slot 09-11 held)

TOMORROW'S SCHEDULE
  Amit   09-11  Asha    held      Held for human review: Question not in FAQ: How much will the repair cost?
```

```text
CASE 8: Do not call me again

--- Visit 1: Asha (09-11) ---
Agent: Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.
Asha: 1
Agent: Thank you, your visit is confirmed.
Agent: Tell me the problem, a landmark and a time you prefer.
Asha: Do not call me again
Agent: Understood. We will not call you again.
[Sent to human: review] Asked not to be called again
=> Human: Asked not to be called again (slot 09-11 held)

TOMORROW'S SCHEDULE
  Amit   09-11  Asha    held      Held for human review: Asked not to be called again
```
