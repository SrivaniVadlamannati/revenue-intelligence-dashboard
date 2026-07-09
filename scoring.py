"""
scoring.py

Turns raw lead + enrichment data into a 0-100 lead score. Kept as pure
functions (no DB access) so the scoring logic can be unit tested on its own
and reused by both the Flask API and the automation worker.
"""

STAGE_WEIGHTS = {
    "New": 0.2,
    "Contacted": 0.35,
    "Qualified": 0.6,
    "Proposal Sent": 0.75,
    "Negotiation": 0.9,
    "Closed Won": 1.0,
    "Closed Lost": 0.0,
}

SOURCE_WEIGHTS = {
    "Inbound Demo": 0.9,
    "Referral": 0.85,
    "Webinar": 0.6,
    "Content Download": 0.5,
    "Outbound Cold Email": 0.35,
}


def score_lead(lead: dict, enrichment: dict) -> int:
    """
    Combine deal economics, funnel stage, lead source quality, and company
    enrichment signals into a single 0-100 score.

    Weighting (tunable):
      - 30% funnel stage
      - 15% lead source quality
      - 25% company intent score (from enrichment)
      - 15% deal size, normalized
      - 15% hiring/growth momentum (from enrichment)
    """
    stage_component = STAGE_WEIGHTS.get(lead["stage"], 0.2)
    source_component = SOURCE_WEIGHTS.get(lead["source"], 0.4)
    intent_component = enrichment.get("intent_score", 0.4)
    growth_component = max(0, enrichment.get("growth_signal", 0)) + enrichment.get("hiring_signal", 0)
    growth_component = min(growth_component / 1.3, 1.0)  # normalize to ~0-1

    deal_value = lead["deal_value"]
    deal_component = min(deal_value / 150_000, 1.0)

    raw = (
        0.30 * stage_component
        + 0.15 * source_component
        + 0.25 * intent_component
        + 0.15 * deal_component
        + 0.15 * growth_component
    )

    return round(raw * 100)


def score_all_leads(leads: list[dict], enrichment_by_company: dict) -> list[dict]:
    """Attach a fresh `score` to every lead dict and return the updated list."""
    scored = []
    for lead in leads:
        enrichment = enrichment_by_company.get(lead["company_id"], {})
        lead = dict(lead)
        lead["score"] = score_lead(lead, enrichment)
        lead["enrichment"] = enrichment
        scored.append(lead)
    return scored
