import os

import duckdb
import plotly.express as px
import plotly.graph_objects as go
import psycopg2
import streamlit as st

st.set_page_config(page_title="Hospital ADT Pipeline", layout="wide")

DUCKDB_PATH = os.environ.get("DUCKDB_PATH", "../dbt/dbt.duckdb")
PGHOST = os.environ.get("PGHOST", "localhost")
PGPASSWORD = os.environ.get("PGPASSWORD", "change_me")


@st.cache_resource
def get_duckdb_conn():
    return duckdb.connect(DUCKDB_PATH, read_only=True)


def get_postgres_count():
    conn = psycopg2.connect(host=PGHOST, port=5432, dbname="hospital", user="adt_admin", password=PGPASSWORD)
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM encounters")
    count = cur.fetchone()[0]
    conn.close()
    return count


con = get_duckdb_conn()

st.title("Hospital ADT Real-Time CDC Pipeline")
st.caption("Postgres -> Debezium -> Kafka -> Spark Structured Streaming -> Delta Lake (MinIO) -> dbt -> Gold")

st.header("Pipeline Health")
col1, col2, col3, col4 = st.columns(4)

postgres_count = get_postgres_count()
silver_count = con.sql("select count(*) from main.silver_encounters_current").fetchone()[0]
gold_sum = con.sql("select sum(total_encounters) from main.gold_census_by_class").fetchone()[0]

col1.metric("Postgres (source)", f"{postgres_count:,}")
col2.metric("Silver (current)", f"{silver_count:,}", delta=silver_count - postgres_count)
col3.metric("Gold (census sum)", f"{gold_sum:,}", delta=gold_sum - postgres_count)
col4.metric("Row Parity", "PASS" if silver_count == postgres_count else "FAIL")

st.divider()

col1, col2 = st.columns(2)

with col1:
    st.subheader("Census by Encounter Class")
    census_df = con.sql("select * from main.gold_census_by_class order by total_encounters desc").df()
    fig = px.bar(census_df, x="encounterclass", y="total_encounters",
                 hover_data=["currently_active"], color="encounterclass")
    st.plotly_chart(fig, use_container_width=True)
    st.caption("Only classes with 5+ encounters shown, to avoid misleading small-sample bars.")

with col2:
    st.subheader("Length of Stay (Admission-Type Only)")
    los_df = con.sql("select * from main.gold_length_of_stay order by avg_los_hours desc").df()
    fig = px.bar(los_df, x="encounterclass", y="avg_los_hours",
                 hover_data=["n", "median_los_hours"], color="encounterclass")
    st.plotly_chart(fig, use_container_width=True)
    st.caption("n = sample size per class, shown on hover. Classes with fewer than 5 encounters excluded.")

st.divider()

st.subheader("ADT Event Volume Over Time")
volume_df = con.sql("select * from main.gold_adt_volume_daily order by day").df()
fig = px.line(volume_df, x="day", y="event_count", color="encounterclass", markers=True)
st.plotly_chart(fig, use_container_width=True)
st.caption("Inpatient, emergency, and urgentcare only. Days with fewer than 3 events excluded.")

st.divider()

st.subheader("Unit Transfer Flow")
transfers_df = con.sql("select * from main.gold_unit_transfers order by transfer_count desc").df()
units = list(set(transfers_df["from_unit"]) | set(transfers_df["to_unit"]))
unit_index = {u: i for i, u in enumerate(units)}

fig = go.Figure(data=[go.Sankey(
    node=dict(label=units, pad=15, thickness=20),
    link=dict(
        source=[unit_index[u] for u in transfers_df["from_unit"]],
        target=[unit_index[u] for u in transfers_df["to_unit"]],
        value=transfers_df["transfer_count"],
    ),
)])
st.plotly_chart(fig, use_container_width=True)
st.caption("Transfer pairs with fewer than 3 occurrences excluded.")

with st.expander("Raw transfer counts"):
    st.dataframe(transfers_df, use_container_width=True)
