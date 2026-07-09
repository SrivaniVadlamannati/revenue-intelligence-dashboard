"""
streamlit_app.py

Interactive Streamlit dashboard for exploring leads and rerunning the
enrichment/scoring pipeline live. This is the "extended to additional data
sources over time" surface -- filters here are meant to be a starting point
for slicing leads by industry, stage, and score threshold.

Run with:  streamlit run streamlit_app.py
"""

import pandas as pd
import streamlit as st

from database import init_db, seed_data, get_all_leads_with_company
from automation_worker import run_refresh_cycle

st.set_page_config(page_title="Revenue Intelligence", layout="wide")

init_db()
seed_data()


@st.cache_data(ttl=30)
def load_leads() -> pd.DataFrame:
    leads = get_all_leads_with_company()
    return pd.DataFrame(leads)


st.title("Revenue Intelligence Dashboard")
st.caption("Live lead scoring and enrichment monitor")

col_a, col_b = st.columns([1, 5])
with col_a:
    if st.button("Refresh scores"):
        with st.spinner("Re-running enrichment + scoring..."):
            run_refresh_cycle()
        load_leads.clear()
        st.success("Scores updated.")

df = load_leads()

if df.empty:
    st.warning("No lead data found. Run `python automation_worker.py --once` first.")
    st.stop()

# --- Filters ---
with st.sidebar:
    st.header("Filters")
    industries = st.multiselect("Industry", sorted(df["industry"].unique()), default=list(df["industry"].unique()))
    stages = st.multiselect("Stage", sorted(df["stage"].unique()), default=list(df["stage"].unique()))
    min_score = st.slider("Minimum score", 0, 100, 0)

filtered = df[
    df["industry"].isin(industries)
    & df["stage"].isin(stages)
    & (df["score"] >= min_score)
]

# --- Top metrics ---
m1, m2, m3, m4 = st.columns(4)
m1.metric("Leads shown", len(filtered))
m2.metric("Open pipeline value", f"${filtered.loc[filtered['stage'] != 'Closed Lost', 'deal_value'].sum():,.0f}")
m3.metric("Average score", f"{filtered['score'].mean():.1f}" if len(filtered) else "-")
m4.metric("Companies represented", filtered["company_id"].nunique())

st.divider()

# --- Charts ---
c1, c2 = st.columns(2)
with c1:
    st.subheader("Leads by stage")
    st.bar_chart(filtered["stage"].value_counts())

with c2:
    st.subheader("Pipeline value by industry")
    st.bar_chart(filtered.groupby("industry")["deal_value"].sum())

st.subheader("Score distribution")
st.bar_chart(filtered["score"].value_counts().sort_index())

st.divider()

# --- Lead table ---
st.subheader("Lead detail")
display_cols = [
    "contact_name", "title", "company_name", "industry", "employee_range",
    "source", "stage", "score", "deal_value", "last_updated",
]
st.dataframe(
    filtered[display_cols].sort_values("score", ascending=False),
    use_container_width=True,
    hide_index=True,
)
