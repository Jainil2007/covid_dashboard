import datetime
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

from data_loader import load_data

st.set_page_config(
    page_title="COVID-19 Analytics Dashboard",
    page_icon="🦠",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom Styling
st.markdown(
    """
    <style>
    .metric-card {
        background-color: #f8f9fa;
        border-radius: 8px;
        padding: 16px;
        border-left: 5px solid #1f77b4;
        box-shadow: 0 1px 3px rgba(0,0,0,0.1);
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 12px;
    }
    .stTabs [data-baseweb="tab"] {
        font-size: 1.1rem;
        padding: 10px 20px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def format_number(val: float) -> str:
    """Format large numbers for metrics display."""
    if val >= 1_000_000_000:
        return f"{val / 1_000_000_000:.2f} B"
    if val >= 1_000_000:
        return f"{val / 1_000_000:.2f} M"
    if val >= 1_000:
        return f"{val / 1_000:.2f} K"
    return f"{int(val):,}"


@st.cache_data
def get_india_data(df: pd.DataFrame) -> pd.DataFrame:
    return df[df["location"] == "India"].copy()


@st.cache_data
def get_country_filtered_data(df: pd.DataFrame, min_date: datetime.date, max_date: datetime.date) -> pd.DataFrame:
    mask = (df["date"].dt.date >= min_date) & (df["date"].dt.date <= max_date)
    return df[mask]


def main():
    st.title("🦠 COVID-19 Global & India Analytics Dashboard")
    st.caption("Data source: Our World in Data (OWID) COVID-19 Repository")

    # Load data with a clean spinner
    with st.spinner("Fetching latest COVID-19 dataset..."):
        try:
            df = load_data()
        except Exception as e:
            st.error(f"Failed to load dataset: {e}")
            return

    # Sidebar Controls
    st.sidebar.header("⚙️ Dashboard Controls")

    min_avail_date = df["date"].min().date()
    max_avail_date = df["date"].max().date()

    selected_date_range = st.sidebar.date_input(
        "Select Date Range",
        value=(min_avail_date, max_avail_date),
        min_value=min_avail_date,
        max_value=max_avail_date,
    )

    if isinstance(selected_date_range, (tuple, list)) and len(selected_date_range) == 2:
        start_date, end_date = selected_date_range
    else:
        start_date, end_date = min_avail_date, max_avail_date

    st.sidebar.markdown("---")
    st.sidebar.markdown("### 📊 About the Data")
    st.sidebar.info(
        "This dashboard provides comprehensive trends on confirmed cases, fatalities, "
        "and vaccination rollouts at both regional (India) and global scales."
    )
    st.sidebar.write(f"**Latest Data Record:** {max_avail_date.strftime('%b %d, %Y')}")

    # Tabs
    tab_india, tab_global = st.tabs(
        ["🇮🇳 India In-Depth Analytics", "🌍 Global Overview"]
    )

    # -------------------------------------------------------------------------
    # TAB 1: India In-Depth Analytics
    # -------------------------------------------------------------------------
    with tab_india:
        india_all = get_india_data(df)
        india_filtered = india_all[
            (india_all["date"].dt.date >= start_date) & (india_all["date"].dt.date <= end_date)
        ]

        if india_all.empty:
            st.warning("No data available for India.")
        else:
            # Latest available snapshot for India metrics
            latest_india = india_all.iloc[-1]
            tot_cases = latest_india.get("total_cases", 0)
            tot_deaths = latest_india.get("total_deaths", 0)
            tot_vaccinations = latest_india.get("total_vaccinations", 0)
            cfr = (tot_deaths / tot_cases * 100) if tot_cases > 0 else 0.0

            # KPI Metric Cards
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Total Cases", format_number(tot_cases))
            with col2:
                st.metric("Total Deaths", format_number(tot_deaths))
            with col3:
                st.metric("Total Vaccinations", format_number(tot_vaccinations))
            with col4:
                st.metric("Case Fatality Rate (CFR)", f"{cfr:.2f}%")

            st.markdown("---")

            # Chart 1: Daily Cases vs. Daily Deaths (Dual Axis)
            st.subheader("📈 Daily Cases vs. Daily Deaths Over Time")

            if not india_filtered.empty:
                fig_cases_deaths = make_subplots(specs=[[{"secondary_y": True}]])

                # Daily cases trace
                fig_cases_deaths.add_trace(
                    go.Scatter(
                        x=india_filtered["date"],
                        y=india_filtered["new_cases_smoothed"].replace(0, np.nan),
                        name="Daily Cases (7-day avg)",
                        line=dict(color="#1f77b4", width=2),
                        mode="lines",
                    ),
                    secondary_y=False,
                )

                # Daily deaths trace
                fig_cases_deaths.add_trace(
                    go.Scatter(
                        x=india_filtered["date"],
                        y=india_filtered["new_deaths_smoothed"].replace(0, np.nan),
                        name="Daily Deaths (7-day avg)",
                        line=dict(color="#d62728", width=2),
                        mode="lines",
                    ),
                    secondary_y=True,
                )

                fig_cases_deaths.update_layout(
                    title="Daily New Cases vs. New Deaths in India",
                    xaxis_title="Date",
                    hovermode="x unified",
                    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
                    margin=dict(l=20, r=20, t=50, b=20),
                )
                fig_cases_deaths.update_yaxes(title_text="Daily Confirmed Cases", secondary_y=False)
                fig_cases_deaths.update_yaxes(title_text="Daily Confirmed Deaths", secondary_y=True)

                st.plotly_chart(fig_cases_deaths, use_container_width=True)

                # Chart 2: Vaccination Progress Curve
                st.subheader("💉 Vaccination Progress Curve")
                vax_data = india_filtered[
                    (india_filtered["total_vaccinations"] > 0)
                    | (india_filtered["people_vaccinated"] > 0)
                    | (india_filtered["people_fully_vaccinated"] > 0)
                ]

                if not vax_data.empty:
                    fig_vax = go.Figure()
                    fig_vax.add_trace(
                        go.Scatter(
                            x=vax_data["date"],
                            y=vax_data["total_vaccinations"],
                            mode="lines",
                            name="Total Doses Administered",
                            line=dict(color="#2ca02c", width=2.5),
                        )
                    )
                    fig_vax.add_trace(
                        go.Scatter(
                            x=vax_data["date"],
                            y=vax_data["people_vaccinated"],
                            mode="lines",
                            name="At Least 1 Dose",
                            line=dict(color="#17becf", width=2),
                        )
                    )
                    fig_vax.add_trace(
                        go.Scatter(
                            x=vax_data["date"],
                            y=vax_data["people_fully_vaccinated"],
                            mode="lines",
                            name="Fully Vaccinated",
                            line=dict(color="#9467bd", width=2),
                        )
                    )
                    fig_vax.update_layout(
                        title="Cumulative Vaccination Progress in India",
                        xaxis_title="Date",
                        yaxis_title="Total Count",
                        hovermode="x unified",
                        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
                        margin=dict(l=20, r=20, t=50, b=20),
                    )
                    st.plotly_chart(fig_vax, use_container_width=True)
                else:
                    st.info("No vaccination data available for the selected timeframe.")
            else:
                st.info("No records found for India within the selected date range.")

    # -------------------------------------------------------------------------
    # TAB 2: Global Overview
    # -------------------------------------------------------------------------
    with tab_global:
        st.subheader("🏆 Top 10 Most Affected Nations")

        # Exclude aggregate records (OWID aggregates start with 'OWID_')
        country_df = df[~df["iso_code"].str.startswith("OWID_", na=False)].copy()

        # Get the latest record for each individual country
        latest_countries = (
            country_df.groupby("location", as_index=False)
            .last()
            .sort_values(by="total_cases", ascending=False)
        )

        metric_choice = st.radio(
            "Ranking Metric:",
            ["Total Confirmed Cases", "Total Deaths", "Total Vaccinations"],
            horizontal=True,
        )

        column_map = {
            "Total Confirmed Cases": "total_cases",
            "Total Deaths": "total_deaths",
            "Total Vaccinations": "total_vaccinations",
        }
        selected_col = column_map[metric_choice]

        top_10 = (
            latest_countries.sort_values(by=selected_col, ascending=False)
            .head(10)
            .sort_values(by=selected_col, ascending=True)
        )

        fig_top10 = px.bar(
            top_10,
            x=selected_col,
            y="location",
            orientation="h",
            text=selected_col,
            color=selected_col,
            color_continuous_scale="Reds" if "Deaths" in metric_choice else "Blues",
            title=f"Top 10 Countries by {metric_choice}",
            labels={selected_col: metric_choice, "location": "Country"},
        )
        fig_top10.update_traces(texttemplate="%{text:.3s}", textposition="outside")
        fig_top10.update_layout(
            height=450,
            margin=dict(l=20, r=20, t=50, b=20),
            coloraxis_showscale=False,
        )
        st.plotly_chart(fig_top10, use_container_width=True)

        st.markdown("---")

        # Country Comparison Section
        st.subheader("🔍 Country vs. Global Comparison")

        all_countries = sorted(country_df["location"].unique())
        selected_country = st.selectbox(
            "Select Country to Compare Against Global Aggregates:",
            options=all_countries,
            index=all_countries.index("India") if "India" in all_countries else 0,
        )

        world_latest = df[df["location"] == "World"].iloc[-1] if not df[df["location"] == "World"].empty else None
        country_latest = latest_countries[latest_countries["location"] == selected_country]

        if not country_latest.empty and world_latest is not None:
            c_data = country_latest.iloc[0]

            col_g1, col_g2, col_g3 = st.columns(3)
            with col_g1:
                st.markdown(f"**{selected_country} - Cases**")
                st.metric("Total Cases", format_number(c_data["total_cases"]))
                world_cases = world_latest.get("total_cases", 0)
                pct_cases = (c_data["total_cases"] / world_cases * 100) if world_cases > 0 else 0
                st.caption(f"{pct_cases:.2f}% of global cases")

            with col_g2:
                st.markdown(f"**{selected_country} - Deaths**")
                st.metric("Total Deaths", format_number(c_data["total_deaths"]))
                world_deaths = world_latest.get("total_deaths", 0)
                pct_deaths = (c_data["total_deaths"] / world_deaths * 100) if world_deaths > 0 else 0
                st.caption(f"{pct_deaths:.2f}% of global deaths")

            with col_g3:
                st.markdown(f"**{selected_country} - Vaccinations**")
                st.metric("Total Doses", format_number(c_data["total_vaccinations"]))
                world_vax = world_latest.get("total_vaccinations", 0)
                pct_vax = (c_data["total_vaccinations"] / world_vax * 100) if world_vax > 0 else 0
                st.caption(f"{pct_vax:.2f}% of global vaccinations")

            # Comparative time-series
            st.markdown("#### Cumulative Trend Comparison")
            c_hist = df[df["location"] == selected_country]
            w_hist = df[df["location"] == "World"]

            comp_metric = st.selectbox(
                "Metric to graph over time:",
                ["total_cases", "new_cases_smoothed", "total_deaths", "new_deaths_smoothed", "total_vaccinations"],
                format_func=lambda x: x.replace("_", " ").title(),
            )

            fig_comp = go.Figure()
            fig_comp.add_trace(
                go.Scatter(
                    x=c_hist["date"],
                    y=c_hist[comp_metric],
                    mode="lines",
                    name=f"{selected_country}",
                    line=dict(color="#1f77b4", width=2.5),
                )
            )
            fig_comp.add_trace(
                go.Scatter(
                    x=w_hist["date"],
                    y=w_hist[comp_metric],
                    mode="lines",
                    name="Global (World)",
                    line=dict(color="#ff7f0e", width=2, dash="dash"),
                )
            )
            fig_comp.update_layout(
                title=f"{comp_metric.replace('_', ' ').title()} Comparison: {selected_country} vs. World",
                xaxis_title="Date",
                yaxis_title="Count",
                hovermode="x unified",
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
                margin=dict(l=20, r=20, t=50, b=20),
            )
            st.plotly_chart(fig_comp, use_container_width=True)


if __name__ == "__main__":
    main()
