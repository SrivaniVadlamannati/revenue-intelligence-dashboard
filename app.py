"""
app.py

Flask application exposing:
  - GET /                 -> Chart.js dashboard (server-rendered)
  - GET /api/leads        -> JSON list of leads with company + score
  - GET /api/summary      -> JSON summary stats for dashboard widgets
  - POST /api/refresh      -> trigger a synchronous enrichment/scoring refresh

Run with:  python app.py
Then visit http://127.0.0.1:5000
"""

from collections import Counter, defaultdict
from flask import Flask, jsonify, render_template

from database import init_db, seed_data, get_all_leads_with_company
from automation_worker import run_refresh_cycle

app = Flask(__name__)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/leads")
def api_leads():
    leads = get_all_leads_with_company()
    return jsonify(leads)


@app.route("/api/summary")
def api_summary():
    leads = get_all_leads_with_company()

    total_pipeline_value = sum(l["deal_value"] for l in leads if l["stage"] not in ("Closed Lost",))
    avg_score = round(sum(l["score"] for l in leads) / len(leads), 1) if leads else 0

    by_stage = Counter(l["stage"] for l in leads)
    by_industry_value = defaultdict(int)
    for l in leads:
        by_industry_value[l["industry"]] += l["deal_value"]

    top_leads = sorted(leads, key=lambda l: l["score"], reverse=True)[:5]

    return jsonify(
        {
            "total_leads": len(leads),
            "total_pipeline_value": total_pipeline_value,
            "avg_score": avg_score,
            "by_stage": by_stage,
            "by_industry_value": by_industry_value,
            "top_leads": [
                {
                    "contact_name": l["contact_name"],
                    "company_name": l["company_name"],
                    "score": l["score"],
                    "deal_value": l["deal_value"],
                    "stage": l["stage"],
                }
                for l in top_leads
            ],
        }
    )


@app.route("/api/refresh", methods=["POST"])
def api_refresh():
    updated = run_refresh_cycle()
    return jsonify({"status": "ok", "leads_updated": updated})


if __name__ == "__main__":
    init_db()
    seed_data()
    app.run(debug=True)
