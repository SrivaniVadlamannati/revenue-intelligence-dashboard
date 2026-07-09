"""
database.py

Handles all SQLite database setup and access for the Revenue Intelligence
Dashboard. Using SQLite here so the whole project runs with zero external
services -- swap the connection logic in get_connection() for a
psycopg2/SQLAlchemy connection string if you want to point this at real
Postgres later.
"""

import sqlite3
import random
from contextlib import contextmanager
from pathlib import Path

DB_PATH = Path(__file__).parent / "data" / "revenue_intel.db"

INDUSTRIES = ["SaaS", "Fintech", "Healthcare", "E-commerce", "Manufacturing", "Logistics"]
COMPANY_SIZES = ["1-10", "11-50", "51-200", "201-500", "500+"]
LEAD_SOURCES = ["Inbound Demo", "Outbound Cold Email", "Referral", "Webinar", "Content Download"]
STAGES = ["New", "Contacted", "Qualified", "Proposal Sent", "Negotiation", "Closed Won", "Closed Lost"]


@contextmanager
def get_connection():
    """Yield a SQLite connection with foreign keys enforced and rows as dicts."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db(reset: bool = False):
    """Create tables. If reset=True, drop and recreate everything."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with get_connection() as conn:
        if reset:
            conn.executescript(
                """
                DROP TABLE IF EXISTS lead_score_history;
                DROP TABLE IF EXISTS leads;
                DROP TABLE IF EXISTS companies;
                """
            )

        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS companies (
                company_id      INTEGER PRIMARY KEY AUTOINCREMENT,
                name            TEXT NOT NULL,
                industry        TEXT NOT NULL,
                employee_range  TEXT NOT NULL,
                annual_revenue  INTEGER NOT NULL,
                website         TEXT,
                enriched_at     TEXT
            );

            CREATE TABLE IF NOT EXISTS leads (
                lead_id         INTEGER PRIMARY KEY AUTOINCREMENT,
                company_id      INTEGER NOT NULL REFERENCES companies(company_id),
                contact_name    TEXT NOT NULL,
                title           TEXT,
                source          TEXT NOT NULL,
                stage           TEXT NOT NULL DEFAULT 'New',
                score           INTEGER NOT NULL DEFAULT 0,
                deal_value      INTEGER NOT NULL,
                created_at      TEXT NOT NULL,
                last_updated    TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS lead_score_history (
                history_id      INTEGER PRIMARY KEY AUTOINCREMENT,
                lead_id         INTEGER NOT NULL REFERENCES leads(lead_id),
                score           INTEGER NOT NULL,
                recorded_at     TEXT NOT NULL
            );
            """
        )


def seed_data(num_companies: int = 40, num_leads: int = 120):
    """Populate the DB with realistic-looking sample data if it's empty."""
    from datetime import datetime, timedelta

    with get_connection() as conn:
        existing = conn.execute("SELECT COUNT(*) AS c FROM companies").fetchone()["c"]
        if existing > 0:
            return

        first_names = ["Alex", "Jordan", "Taylor", "Morgan", "Casey", "Riley", "Jamie", "Sam", "Priya", "Wei", "Diego", "Aisha"]
        last_names = ["Chen", "Patel", "Garcia", "Smith", "Nguyen", "Brown", "Kim", "Johnson", "Rossi", "Muller"]
        titles = ["VP Sales", "Director of Ops", "CFO", "Head of Growth", "Procurement Manager", "CTO"]

        company_ids = []
        for i in range(num_companies):
            name = f"{random.choice(['Nimbus','Vertex','Northwind','Cascade','Bright','Anchor','Silverline','Redwood'])} {random.choice(['Systems','Labs','Group','Partners','Works','Analytics'])}"
            industry = random.choice(INDUSTRIES)
            size = random.choice(COMPANY_SIZES)
            revenue = random.randint(500_000, 50_000_000)
            website = f"https://www.{name.lower().replace(' ', '')}.com"
            enriched_at = (datetime.now() - timedelta(days=random.randint(0, 30))).isoformat()

            cur = conn.execute(
                "INSERT INTO companies (name, industry, employee_range, annual_revenue, website, enriched_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (name, industry, size, revenue, website, enriched_at),
            )
            company_ids.append(cur.lastrowid)

        for i in range(num_leads):
            company_id = random.choice(company_ids)
            contact = f"{random.choice(first_names)} {random.choice(last_names)}"
            title = random.choice(titles)
            source = random.choice(LEAD_SOURCES)
            stage = random.choices(STAGES, weights=[20, 20, 20, 15, 10, 10, 5])[0]
            deal_value = random.randint(5_000, 250_000)
            created_at = (datetime.now() - timedelta(days=random.randint(0, 90))).isoformat()
            last_updated = (datetime.now() - timedelta(days=random.randint(0, 10))).isoformat()

            conn.execute(
                "INSERT INTO leads (company_id, contact_name, title, source, stage, score, deal_value, created_at, last_updated) "
                "VALUES (?, ?, ?, ?, ?, 0, ?, ?, ?)",
                (company_id, contact, title, source, stage, deal_value, created_at, last_updated),
            )


def get_all_leads_with_company():
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT l.lead_id, l.contact_name, l.title, l.source, l.stage, l.score,
                   l.deal_value, l.created_at, l.last_updated,
                   c.company_id, c.name AS company_name, c.industry,
                   c.employee_range, c.annual_revenue, c.website, c.enriched_at
            FROM leads l
            JOIN companies c ON c.company_id = l.company_id
            ORDER BY l.score DESC
            """
        ).fetchall()
        return [dict(r) for r in rows]


def update_lead_score(lead_id: int, new_score: int):
    from datetime import datetime

    with get_connection() as conn:
        conn.execute(
            "UPDATE leads SET score = ?, last_updated = ? WHERE lead_id = ?",
            (new_score, datetime.now().isoformat(), lead_id),
        )
        conn.execute(
            "INSERT INTO lead_score_history (lead_id, score, recorded_at) VALUES (?, ?, ?)",
            (lead_id, new_score, datetime.now().isoformat()),
        )


if __name__ == "__main__":
    init_db(reset=True)
    seed_data()
    print(f"Database initialized at {DB_PATH}")
