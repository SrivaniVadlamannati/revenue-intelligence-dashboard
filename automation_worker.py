"""
automation_worker.py

Background automation loop that periodically:
  1. pulls all leads + their companies from the DB
  2. re-runs enrichment for each company
  3. recomputes lead scores
  4. writes updated scores back to the DB (with history)

Run standalone with:  python automation_worker.py --interval 30
This is intentionally decoupled from the Flask/Streamlit apps so it can be
deployed as its own worker process (or a cron job / scheduled task) rather
than tying up a web request thread.
"""

import argparse
import time
import logging
from datetime import datetime

from database import init_db, seed_data, get_all_leads_with_company, update_lead_score, get_connection
from enrichment import enrich_companies
from scoring import score_lead

logging.basicConfig(level=logging.INFO, format="%(asctime)s [worker] %(message)s")
log = logging.getLogger("automation_worker")


def _get_companies_from_leads(leads: list[dict]) -> list[dict]:
    seen = {}
    for l in leads:
        if l["company_id"] not in seen:
            seen[l["company_id"]] = {
                "company_id": l["company_id"],
                "annual_revenue": l["annual_revenue"],
                "employee_range": l["employee_range"],
            }
    return list(seen.values())


def run_refresh_cycle() -> int:
    """Run one full enrichment + scoring pass. Returns number of leads updated."""
    leads = get_all_leads_with_company()
    if not leads:
        log.info("No leads found; skipping cycle.")
        return 0

    companies = _get_companies_from_leads(leads)
    enrichment_by_company = enrich_companies(companies)

    updated = 0
    for lead in leads:
        enrichment = enrichment_by_company.get(lead["company_id"], {})
        new_score = score_lead(lead, enrichment)
        if new_score != lead["score"]:
            update_lead_score(lead["lead_id"], new_score)
            updated += 1

    log.info(f"Refresh cycle complete: {updated}/{len(leads)} leads rescored.")
    return updated


def main():
    parser = argparse.ArgumentParser(description="Revenue intelligence automation worker")
    parser.add_argument("--interval", type=int, default=60, help="Seconds between refresh cycles")
    parser.add_argument("--once", action="store_true", help="Run a single cycle and exit")
    args = parser.parse_args()

    init_db()
    seed_data()

    if args.once:
        run_refresh_cycle()
        return

    log.info(f"Starting automation loop, interval={args.interval}s. Ctrl+C to stop.")
    try:
        while True:
            run_refresh_cycle()
            time.sleep(args.interval)
    except KeyboardInterrupt:
        log.info("Stopped by user.")


if __name__ == "__main__":
    main()
