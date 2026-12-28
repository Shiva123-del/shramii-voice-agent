"""PostgreSQL holds facts that must stay consistent. MongoDB holds flexible records."""
import os
from datetime import datetime, timezone

import psycopg
from dotenv import load_dotenv

load_dotenv()

SLOTS = ["09-11", "11-13", "14-16", "16-18"]

SCHEMA = """
DROP TABLE IF EXISTS final_schedule, call_responses, waiting_list, visits, technicians, customers;
CREATE TABLE customers   (id SERIAL PRIMARY KEY, name TEXT NOT NULL, phone TEXT NOT NULL,
                          do_not_call BOOLEAN NOT NULL DEFAULT FALSE);
CREATE TABLE technicians (id SERIAL PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE visits      (id SERIAL PRIMARY KEY, customer_id INT REFERENCES customers,
                          slot TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'booked');
CREATE TABLE waiting_list(id SERIAL PRIMARY KEY, customer_id INT REFERENCES customers,
                          preferred_slot TEXT NOT NULL, filled BOOLEAN NOT NULL DEFAULT FALSE);
CREATE TABLE call_responses(id SERIAL PRIMARY KEY, visit_id INT REFERENCES visits,
                          response TEXT NOT NULL, at TIMESTAMPTZ NOT NULL DEFAULT now());
CREATE TABLE final_schedule(id SERIAL PRIMARY KEY, technician_id INT REFERENCES technicians,
                          slot TEXT NOT NULL, visit_id INT UNIQUE REFERENCES visits,
                          state TEXT NOT NULL, reason TEXT NOT NULL,
                          UNIQUE (technician_id, slot));   -- one technician, one job per slot
"""

# (name, slot) for the 10 booked visits and the 4 waiting customers
BOOKED = [("Asha", "09-11"), ("Ravi", "09-11"), ("Meena", "09-11"), ("John", "11-13"), ("Sara", "11-13"),
          ("Imran", "11-13"), ("Kavya", "14-16"), ("Deepak", "14-16"), ("Pooja", "16-18"), ("Vikram", "16-18")]
WAITING = [("Nisha", "09-11"), ("Arjun", "11-13"), ("Farah", "14-16"), ("Gopal", "16-18")]


def connect():
    url = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/shramii")
    return psycopg.connect(url, autocommit=True)


def mongo():
    url = os.getenv("MONGO_URL", "mongodb://localhost:27017")
    if url == "mock":                       # in-memory, for automated tests
        import mongomock
        global _mock
        _mock = globals().get("_mock") or mongomock.MongoClient()
        return _mock.shramii
    from pymongo import MongoClient
    return MongoClient(url, serverSelectionTimeoutMS=3000).shramii


def reset():
    with connect() as c:
        c.execute(SCHEMA)
        for t in ("Amit", "Sunil", "Rekha"):
            c.execute("INSERT INTO technicians(name) VALUES (%s)", (t,))
        for i, (name, slot) in enumerate(BOOKED + WAITING, 1):
            cid = c.execute("INSERT INTO customers(name, phone) VALUES (%s,%s) RETURNING id",
                            (name, f"90000000{i:02d}")).fetchone()[0]
            table, col = ("visits", "slot") if i <= len(BOOKED) else ("waiting_list", "preferred_slot")
            c.execute(f"INSERT INTO {table}(customer_id, {col}) VALUES (%s,%s)", (cid, slot))
    m = mongo()
    for name in ("transcripts", "extractions", "decisions"):
        m[name].delete_many({})


def log(collection, doc):
    mongo()[collection].insert_one({**doc, "at": datetime.now(timezone.utc)})


def book(visit_id, preferred, state, reason):
    """Book the preferred slot, else the next free one. The database refuses double booking."""
    order = [preferred] + [s for s in SLOTS if s != preferred]
    with connect() as c:
        for slot in order:
            for (tech,) in c.execute("SELECT id FROM technicians ORDER BY id").fetchall():
                row = c.execute(
                    "INSERT INTO final_schedule(technician_id, slot, visit_id, state, reason) "
                    "VALUES (%s,%s,%s,%s,%s) ON CONFLICT (technician_id, slot) DO NOTHING RETURNING id",
                    (tech, slot, visit_id, state, reason)).fetchone()
                if row:
                    return slot
    return None
