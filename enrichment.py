"""
enrichment.py

Simulates a third-party data enrichment provider (the kind of role a
Clearbit / ZoomInfo / Apollo API would play in a real deployment). In place
of live external calls, this module derives enrichment signals from data
already in the database plus light randomized "market signal" noise, so the
rest of the system (scoring, dashboards) can be developed and demoed without
needing paid API keys.

To wire in a real provider: replace `fetch_company_signals()` with an actual
HTTP call and keep the same return shape so nothing downstream has to change.
"""

import random
from datetime import datetime


def fetch_company_signals(company: dict) -> dict:
    """
    Return a dict of enrichment signals for a company. In production this
    is where you'd call an external enrichment API. Here we derive
    plausible signals from fields already on the company record.
    """
    revenue = company["annual_revenue"]
    size = company["employee_range"]

    # Larger / higher-revenue companies get a mild positive bias, with
    # randomized noise layered on top to mimic real-world variance.
    size_weight = {"1-10": 0.2, "11-50": 0.4, "51-200": 0.6, "201-500": 0.8, "500+": 1.0}.get(size, 0.5)
    revenue_weight = min(revenue / 25_000_000, 1.0)

    growth_signal = round(random.uniform(-0.1, 0.3) + 0.1 * size_weight, 3)
    hiring_signal = round(random.uniform(0, 1) * size_weight, 3)
    tech_stack_fit = round(random.uniform(0.3, 1.0), 3)
    intent_score = round((0.5 * revenue_weight + 0.3 * hiring_signal + 0.2 * tech_stack_fit), 3)

    return {
        "growth_signal": growth_signal,
        "hiring_signal": hiring_signal,
        "tech_stack_fit": tech_stack_fit,
        "intent_score": intent_score,
        "fetched_at": datetime.now().isoformat(),
    }


def enrich_companies(companies: list[dict]) -> dict[int, dict]:
    """Bulk-enrich a list of company rows, keyed by company_id."""
    return {c["company_id"]: fetch_company_signals(c) for c in companies}
