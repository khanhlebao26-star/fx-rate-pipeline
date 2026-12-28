from pathlib import Path
import os

import altair as alt
import pandas as pd
import psycopg
import streamlit as st
from dotenv import load_dotenv

PROJECT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_DIR / ".env")


def get_connection():
    return psycopg.connect(
        host="localhost",
        port=5434,
        connect_timeout=5,
        dbname=os.environ["POSTGRES_DB"],
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
    )


def load_rates(quote_currency):
    sql = """
        SELECT rate_date, rate::double precision AS rate
        FROM fx_rates
        WHERE base_currency = 'EUR' AND quote_currency = %s
        ORDER BY rate_date;
    """
    with get_connection() as conn:
        rows = conn.execute(sql, (quote_currency,)).fetchall()
    df = pd.DataFrame(rows, columns=["rate_date", "rate"])
    if not df.empty:
        df["rate_date"] = pd.to_datetime(df["rate_date"])
    return df


def show_trend(df, quote):
    chart = (
        alt.Chart(df)
        .mark_line(point=alt.OverlayMarkDef(size=35))
        .encode(
            x=alt.X("rate_date:T", title=None),
            y=alt.Y("rate:Q", title=f"EUR/{quote}", scale=alt.Scale(zero=False)),
            tooltip=[
                alt.Tooltip("rate_date:T", title="Date", format="%Y-%m-%d"),
                alt.Tooltip("rate:Q", title="Rate", format=".4f"),
            ],
        )
        .properties(height=190)
    )
    st.altair_chart(chart, width="stretch")


def show_changes(df):
    chart = (
        alt.Chart(df.dropna(subset=["change_pct"]))
        .mark_bar()
        .encode(
            x=alt.X("rate_date:T", title=None),
            y=alt.Y("change_pct:Q", title="Change (%)"),
            color=alt.condition(
                "datum.change_pct >= 0",
                alt.value("#16a085"),
                alt.value("#e45756"),
            ),
            tooltip=[
                alt.Tooltip("rate_date:T", title="Date", format="%Y-%m-%d"),
                alt.Tooltip("change_pct:Q", title="Change (%)", format=".3f"),
            ],
        )
        .properties(height=190)
    )
    st.altair_chart(chart, width="stretch")


def show_monthly(df, quote):
    monthly = (
        df.assign(month=df["rate_date"].dt.strftime("%Y-%m"))
        .groupby("month", as_index=False)["rate"].mean()
    )
    chart = (
        alt.Chart(monthly)
        .mark_bar(color="#4c78a8")
        .encode(
            x=alt.X("month:N", title=None, sort="ascending", axis=alt.Axis(labelAngle=0)),
            y=alt.Y("rate:Q", title=f"Average EUR/{quote}"),
            tooltip=[
                alt.Tooltip("month:N", title="Month"),
                alt.Tooltip("rate:Q", title="Average", format=".4f"),
            ],
        )
        .properties(height=190)
    )
    st.altair_chart(chart, width="stretch")


st.set_page_config(page_title="FX Rate Dashboard", layout="wide")
st.markdown(
    """<style>
    .block-container {padding-top: 1.5rem; padding-bottom: 1rem;}
    </style>""",
    unsafe_allow_html=True,
)
st.title("FX Rate Dashboard")
st.caption("ECB reference exchange rates via Frankfurter")

filters = st.columns(2)
with filters[0]:
    quote = st.selectbox("Quote currency", ["USD", "GBP", "JPY"])
with filters[1]:
    period = st.selectbox("Chart range", ["All data", "Last 30 days", "Last 90 days"])

try:
    rates = load_rates(quote)
except (psycopg.Error, KeyError):
    st.error("Không thể kết nối PostgreSQL. Kiểm tra Docker và cấu hình .env.")
    st.stop()

if rates.empty:
    st.warning("Chưa có tỷ giá trong PostgreSQL.")
    st.stop()

# Calculate changes before filtering so the first visible observation has a baseline.
rates["change_pct"] = rates["rate"].pct_change() * 100
latest = rates.iloc[-1]
chart_rates = rates.copy()
if period != "All data":
    days = 30 if period == "Last 30 days" else 90
    cutoff = latest["rate_date"] - pd.Timedelta(days=days - 1)
    chart_rates = rates.loc[rates["rate_date"] >= cutoff].copy()

overview, history, converter = st.tabs(["Overview", "Observations", "Converter"])

with overview:
    metrics = st.columns(3)
    with metrics[0]:
        st.metric(f"Latest EUR/{quote}", f"{latest['rate']:.4f}")
    with metrics[1]:
        change = latest["change_pct"]
        st.metric("Latest change", "—" if pd.isna(change) else f"{change:+.3f}%")
    with metrics[2]:
        st.metric("Observation date", latest["rate_date"].strftime("%Y-%m-%d"))

    left, right = st.columns(2)
    with left:
        st.subheader("Exchange Rate Trend")
        show_trend(chart_rates, quote)
    with right:
        st.subheader("Observation Change (%)")
        show_changes(chart_rates)

    left, right = st.columns(2)
    with left:
        st.subheader("Monthly Average")
        show_monthly(chart_rates, quote)
    with right:
        st.subheader("Recent Observations")
        st.dataframe(
            chart_rates.sort_values("rate_date", ascending=False)
            .head(5)
            .assign(rate_date=lambda data: data["rate_date"].dt.date)
            .round({"rate": 4, "change_pct": 3}),
            hide_index=True,
            width="stretch",
            height=220,
        )

with history:
    st.subheader("Observation History")
    st.dataframe(
        rates.sort_values("rate_date", ascending=False),
        hide_index=True,
        width="stretch",
    )

with converter:
    st.subheader("Currency Converter")
    st.caption(f"Using the reference rate from {latest['rate_date'].date()}.")
    amount = st.number_input("Amount in EUR", min_value=0.0, value=100.0, step=10.0)
    converted = amount * float(latest["rate"])
    st.write(f"{amount:,.2f} EUR = {converted:,.2f} {quote}")
