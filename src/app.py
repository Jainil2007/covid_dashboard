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
    if pd.isna(val) or val is None:
        return "N/A"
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


def get_country_summary(country_df: pd.DataFrame) -> pd.DataFrame:
    """Computes accurate max cumulative numbers and latest stats per country."""
    summary = (
        country_df.groupby("location", as_index=False)
        .agg(
            {
                "continent": "last",
                "iso_code": "last",
                "population": "max",
                "total_cases": "max",
                "total_deaths": "max",
                "total_vaccinations": "max",
                "people_vaccinated": "max",
                "people_fully_vaccinated": "max",
                "total_cases_per_million": "max",
                "total_deaths_per_million": "max",
                "people_vaccinated_per_hundred": "max",
                "gdp_per_capita": "last",
            }
        )
    )
    return summary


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

    # Smoothing Toggle
    apply_rolling_avg = st.sidebar.checkbox("Apply 7-day Rolling Average to Daily Curves", value=True)

    st.sidebar.markdown("---")
    st.sidebar.markdown("### 📊 About the Data")
    st.sidebar.info(
        "This dashboard provides comprehensive trends on confirmed cases, fatalities, "
        "lockdown strictness, positivity rates, and vaccination rollouts at regional and global scales."
    )
    st.sidebar.write(f"**Latest Record:** {max_avail_date.strftime('%b %d, %Y')}")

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
        ].copy()

        if india_all.empty:
            st.warning("No data available for India.")
        else:
            # Metrics from peak cumulative values
            tot_cases = india_all["total_cases"].max(skipna=True)
            tot_deaths = india_all["total_deaths"].max(skipna=True)
            tot_vaccinations = india_all["total_vaccinations"].max(skipna=True)
            cfr = (tot_deaths / tot_cases * 100) if (tot_cases and tot_cases > 0) else 0.0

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

            if not india_filtered.empty:
                # Chart 1: Daily Cases vs. Daily Deaths (Dual Axis)
                st.subheader("📈 Daily Cases vs. Daily Deaths Over Time")

                case_col = "new_cases_smoothed" if apply_rolling_avg else "new_cases"
                death_col = "new_deaths_smoothed" if apply_rolling_avg else "new_deaths"
                case_label = "Daily Cases (7-day avg)" if apply_rolling_avg else "Daily Cases (Raw)"
                death_label = "Daily Deaths (7-day avg)" if apply_rolling_avg else "Daily Deaths (Raw)"

                fig_cases_deaths = make_subplots(specs=[[{"secondary_y": True}]])

                fig_cases_deaths.add_trace(
                    go.Scatter(
                        x=india_filtered["date"],
                        y=india_filtered[case_col].replace(0, np.nan),
                        name=case_label,
                        line=dict(color="#1f77b4", width=2),
                        mode="lines",
                    ),
                    secondary_y=False,
                )

                fig_cases_deaths.add_trace(
                    go.Scatter(
                        x=india_filtered["date"],
                        y=india_filtered[death_col].replace(0, np.nan),
                        name=death_label,
                        line=dict(color="#d62728", width=2),
                        mode="lines",
                    ),
                    secondary_y=True,
                )

                fig_cases_deaths.update_layout(
                    title=f"India: {case_label} vs. {death_label}",
                    xaxis_title="Date",
                    hovermode="x unified",
                    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
                    margin=dict(l=20, r=20, t=50, b=20),
                )
                fig_cases_deaths.update_yaxes(title_text="Daily Cases", secondary_y=False)
                fig_cases_deaths.update_yaxes(title_text="Daily Deaths", secondary_y=True)

                st.plotly_chart(fig_cases_deaths, width="stretch")

                col_chart1, col_chart2 = st.columns(2)

                # Chart 2: Test Positivity Rate (%)
                with col_chart1:
                    st.subheader("🧪 Test Positivity Rate (%) Over Time")
                    pos_df = india_filtered.dropna(subset=["positive_rate"]).copy()
                    if not pos_df.empty:
                        pos_df["pos_pct"] = pos_df["positive_rate"] * 100
                        if apply_rolling_avg:
                            pos_df["pos_display"] = pos_df["pos_pct"].rolling(7, min_periods=1).mean()
                            pos_legend = "Positivity Rate % (7-day avg)"
                        else:
                            pos_display_col = "pos_pct"
                            pos_df["pos_display"] = pos_df[pos_display_col]
                            pos_legend = "Positivity Rate %"

                        fig_pos = px.line(
                            pos_df,
                            x="date",
                            y="pos_display",
                            title="India: COVID-19 Test Positivity Rate",
                            labels={"pos_display": "Positivity Rate (%)", "date": "Date"},
                            color_discrete_sequence=["#ff7f0e"],
                        )
                        # WHO 5% threshold indicator line
                        fig_pos.add_hline(
                            y=5.0,
                            line_dash="dash",
                            line_color="green",
                            annotation_text="WHO 5% Benchmark",
                            annotation_position="top left",
                        )
                        fig_pos.update_layout(
                            hovermode="x unified",
                            margin=dict(l=20, r=20, t=50, b=20),
                            yaxis_ticksuffix="%",
                        )
                        st.plotly_chart(fig_pos, width="stretch")
                    else:
                        st.info("No test positivity rate data recorded for the selected date range.")

                # Chart 3: Lockdown Stringency Index
                with col_chart2:
                    st.subheader("🛡️ Government Stringency Index")
                    stringency_df = india_filtered.dropna(subset=["stringency_index"]).copy()
                    if not stringency_df.empty:
                        fig_stringency = px.area(
                            stringency_df,
                            x="date",
                            y="stringency_index",
                            title="India: Government Response Stringency Index (0-100)",
                            labels={"stringency_index": "Stringency Score", "date": "Date"},
                            color_discrete_sequence=["#2ca02c"],
                        )
                        fig_stringency.update_layout(
                            hovermode="x unified",
                            yaxis_range=[0, 105],
                            margin=dict(l=20, r=20, t=50, b=20),
                        )
                        st.plotly_chart(fig_stringency, width="stretch")
                    else:
                        st.info("No stringency index data recorded for the selected date range.")

                # Chart 4: Cumulative Vaccination Progress
                st.subheader("💉 Vaccination Rollout Progress")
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
                    st.plotly_chart(fig_vax, width="stretch")
                else:
                    st.info("No vaccination data available for the selected timeframe.")
            else:
                st.info("No records found for India within the selected date range.")

    # -------------------------------------------------------------------------
    # TAB 2: Global Overview
    # -------------------------------------------------------------------------
    with tab_global:
        # Exclude aggregate records (OWID aggregates start with 'OWID_')
        country_df = df[~df["iso_code"].str.startswith("OWID_", na=False)].copy()
        country_summary = get_country_summary(country_df)

        st.subheader("🏆 Top 10 Most Affected Nations")

        col_metric_type, col_metric_name = st.columns(2)
        with col_metric_type:
            view_mode = st.radio(
                "Data Representation:",
                ["Total Numbers", "Per Million / Per Capita"],
                horizontal=True,
            )

        with col_metric_name:
            if view_mode == "Total Numbers":
                metric_options = {
                    "Total Confirmed Cases": "total_cases",
                    "Total Deaths": "total_deaths",
                    "Total Vaccinations": "total_vaccinations",
                }
            else:
                metric_options = {
                    "Cases Per Million": "total_cases_per_million",
                    "Deaths Per Million": "total_deaths_per_million",
                    "Vaccination Rate (% with at least 1 dose)": "people_vaccinated_per_hundred",
                }

            selected_label = st.selectbox("Ranking Metric:", list(metric_options.keys()))
            selected_col = metric_options[selected_label]

        top_10 = (
            country_summary.dropna(subset=[selected_col])
            .sort_values(by=selected_col, ascending=False)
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
            color_continuous_scale="Reds" if "Death" in selected_label else "Blues",
            title=f"Top 10 Countries by {selected_label}",
            labels={selected_col: selected_label, "location": "Country"},
        )
        if view_mode == "Total Numbers":
            fig_top10.update_traces(texttemplate="%{text:.3s}", textposition="outside")
        else:
            fig_top10.update_traces(texttemplate="%{text:,.1f}", textposition="outside")

        fig_top10.update_layout(
            height=450,
            margin=dict(l=20, r=20, t=50, b=20),
            coloraxis_showscale=False,
        )
        st.plotly_chart(fig_top10, width="stretch")

        st.markdown("---")

        # Advanced Global Scatter Comparison
        st.subheader("🌐 Global Socio-Economic Analysis: GDP per Capita vs. Vaccination Rate")

        scatter_df = country_summary.dropna(
            subset=["gdp_per_capita", "people_vaccinated_per_hundred", "continent"]
        ).copy()
        scatter_df = scatter_df[scatter_df["gdp_per_capita"] > 0]
        scatter_df["pop_size"] = scatter_df["population"].fillna(1_000_000).clip(lower=1_000_000)

        fig_scatter = px.scatter(
            scatter_df,
            x="gdp_per_capita",
            y="people_vaccinated_per_hundred",
            size="pop_size",
            color="continent",
            hover_name="location",
            log_x=True,
            size_max=45,
            labels={
                "gdp_per_capita": "GDP per Capita (USD, Log Scale)",
                "people_vaccinated_per_hundred": "Vaccination Rate (% at least 1 dose)",
                "continent": "Continent",
                "pop_size": "Population",
            },
            title="Correlation: GDP per Capita vs. Population Vaccination Rate",
        )
        fig_scatter.update_layout(
            hovermode="closest",
            margin=dict(l=20, r=20, t=50, b=20),
            yaxis_ticksuffix="%",
        )
        st.plotly_chart(fig_scatter, width="stretch")

        st.markdown("---")

        # Country Comparison Section
        st.subheader("🔍 Country vs. Global Comparison")

        all_countries = sorted(country_summary["location"].unique())
        selected_country = st.selectbox(
            "Select Country to Compare Against Global Aggregates:",
            options=all_countries,
            index=all_countries.index("India") if "India" in all_countries else 0,
        )

        world_data = df[df["location"] == "World"]
        world_cases = world_data["total_cases"].max(skipna=True) if not world_data.empty else 0
        world_deaths = world_data["total_deaths"].max(skipna=True) if not world_data.empty else 0
        world_vax = world_data["total_vaccinations"].max(skipna=True) if not world_data.empty else 0

        country_match = country_summary[country_summary["location"] == selected_country]

        if not country_match.empty and not world_data.empty:
            c_data = country_match.iloc[0]

            col_g1, col_g2, col_g3 = st.columns(3)
            with col_g1:
                st.markdown(f"**{selected_country} - Cases**")
                c_cases = c_data["total_cases"]
                st.metric("Total Cases", format_number(c_cases))
                pct_cases = (c_cases / world_cases * 100) if (world_cases and world_cases > 0) else 0
                st.caption(f"{pct_cases:.2f}% of global cases")

            with col_g2:
                st.markdown(f"**{selected_country} - Deaths**")
                c_deaths = c_data["total_deaths"]
                st.metric("Total Deaths", format_number(c_deaths))
                pct_deaths = (c_deaths / world_deaths * 100) if (world_deaths and world_deaths > 0) else 0
                st.caption(f"{pct_deaths:.2f}% of global deaths")

            with col_g3:
                st.markdown(f"**{selected_country} - Vaccinations**")
                c_vax = c_data["total_vaccinations"]
                st.metric("Total Doses", format_number(c_vax))
                pct_vax = (c_vax / world_vax * 100) if (world_vax and world_vax > 0) else 0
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
            st.plotly_chart(fig_comp, width="stretch")


if __name__ == "__main__":
    main()
