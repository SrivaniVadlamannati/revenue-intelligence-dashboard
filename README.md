# Revenue Intelligence Dashboard & Automation System

A lead-scoring and revenue intelligence tool with two front ends (Flask +
Chart.js, and Streamlit) sitting on top of a shared SQLite data layer, an
enrichment module, and a background automation worker that keeps lead
scores current.

## How it's put together

```
revenue-intelligence-dashboard/
├── app.py                 # Flask app: REST API + Chart.js dashboard
├── streamlit_app.py       # Streamlit interactive dashboard
├── database.py            # SQLite schema, connection handling, seed data
├── enrichment.py          # Simulated company enrichment signals
├── scoring.py             # Lead scoring formula (pure functions)
├── automation_worker.py   # Background loop: re-enrich + rescore leads
├── requirements.txt
├── templates/index.html
├── static/dashboard.js
├── static/dashboard.css
└── data/                  # SQLite DB lives here (gitignored)
```

**Data flow:** `automation_worker.py` pulls leads from `database.py`, asks
`enrichment.py` for fresh company signals, feeds both into `scoring.py`,
and writes the new scores back to SQLite (with a history table so you can
track score drift over time). Both `app.py` and `streamlit_app.py` just
read from that same database, so they always show consistent numbers.

`enrichment.py` is written as a swap-in point: right now it derives
signals from data already on the company record plus randomized noise (so
the project runs with zero API keys), but the function signature is shaped
so you could drop in a real Clearbit/Apollo/ZoomInfo call without touching
scoring or the dashboards.

## Local setup

```bash
git clone https://github.com/<your-username>/revenue-intelligence-dashboard.git
cd revenue-intelligence-dashboard

python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

pip install -r requirements.txt
```

## Running it

**1. Seed the database and run one scoring pass:**
```bash
python automation_worker.py --once
```

**2. Flask dashboard (Chart.js):**
```bash
python app.py
# visit http://127.0.0.1:5000
```

**3. Streamlit dashboard (interactive filters):**
```bash
streamlit run streamlit_app.py
```

**4. Keep scores live in the background** (run alongside either dashboard):
```bash
python automation_worker.py --interval 60
```

## API endpoints (Flask)

| Method | Path            | Description                          |
|--------|-----------------|---------------------------------------|
| GET    | `/`             | Dashboard page                        |
| GET    | `/api/leads`    | All leads with company + score        |
| GET    | `/api/summary`  | Aggregated stats for dashboard cards  |
| POST   | `/api/refresh`  | Run a synchronous enrichment/scoring pass |

## Notes / next steps

- Swap `database.py`'s `get_connection()` for a `psycopg2`/SQLAlchemy
  connection to move off SQLite onto Postgres.
- `enrichment.py` is the seam for wiring in a real enrichment API.
- `scoring.py` weights are tunable constants at the top of the file —
  no need to touch calling code to experiment with the formula.

## Uploading to GitHub

```bash
cd revenue-intelligence-dashboard

git init
git add .
git commit -m "Initial commit: revenue intelligence dashboard"

# Create the repo on GitHub first (via github.com or gh CLI), then:
git remote add origin https://github.com/<your-username>/revenue-intelligence-dashboard.git
git branch -M main
git push -u origin main
```

If you'd rather use the GitHub CLI to create the repo in one step:
```bash
gh repo create revenue-intelligence-dashboard --public --source=. --remote=origin --push
```

A `.gitignore` is already included so the local SQLite file, virtual
environment, and Python cache folders won't get committed.
