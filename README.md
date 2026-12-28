# Voice AI Agent: repair visit confirmation (text simulation)

## Setup
1. Start the databases: `docker compose up -d`
2. `python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt`
3. `cp .env.example .env` and add your model key and LangSmith key.

## Run
| Command | What it does |
|---|---|
| `python run.py` | The full day: 10 calls, waiting list, final schedule |
| `python run.py --case 6` | One of the 8 test cases |
| `python run.py --talk` | You type as the customer |
| `python run.py --fail` | A failing run, for the failed LangSmith trace |
| `python queries_mongo.py` | Cases sent to a human |
| `pytest -q` | All 8 cases and the double-booking check (needs PostgreSQL only) |

## Flow
```mermaid
flowchart LR
  S([start]) --> C[Calling agent]
  C -- 1 or 3 --> D[Detail agent]
  C -- cancel --> X[Decision agent]
  C -- wrong key / no answer --> H[Human handoff]
  D -- unclear / urgent / unknown / do not call --> H
  D -- clear --> X
  H --> X
  X --> E([end])
```
After all calls, the waiting list fills the free slots.

## Why two databases
- **PostgreSQL** holds customers, visits, technicians, the waiting list, call responses and the schedule. These are linked facts that must stay correct. `UNIQUE (technician_id, slot)` makes double booking impossible, even if two processes try at once.
- **MongoDB** holds transcripts, extracted JSON and decision logs. Their shape varies from call to call and they are only appended and searched.

SQL query (schedule by technician): `queries.sql`. MongoDB query: `queries_mongo.py`.

## Choices
- Safety words and "do not call" are checked by plain code too, so they never depend on the model.
- A vague time is never turned into a slot.
- RAG uses keyword search (BM25) over `data/faq.md`, which is enough for a list this short.
- Unconfirmed visits keep their slot as `held`, so no technician is sent until a person confirms.
- Human handoff is a queue (MongoDB `decisions` with `to_human: true`); the run does not pause.

## Limits
Text simulation with mock data; no real phone calls or speech recognition. The offline rule fallback is for tests only.

## Results

- [8 test cases](docs/test_results.md)
- [Full day run and MongoDB query output](docs/sample_run.txt)
