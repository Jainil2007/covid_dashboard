import pandas as pd
import streamlit as st

DATA_URL = "https://raw.githubusercontent.com/owid/covid-19-data/master/public/data/owid-covid-data.csv"

# Relevant columns to optimize memory usage and performance
COLUMNS_TO_USE = [
    "iso_code",
    "continent",
    "location",
    "date",
    "total_cases",
    "new_cases",
    "new_cases_smoothed",
    "total_deaths",
    "new_deaths",
    "new_deaths_smoothed",
    "total_cases_per_million",
    "total_deaths_per_million",
    "total_vaccinations",
    "people_vaccinated",
    "people_fully_vaccinated",
    "total_boosters",
    "population",
]


@st.cache_data(show_spinner=False, ttl=3600 * 24)
def load_data() -> pd.DataFrame:
    """
    Downloads and caches the COVID-19 dataset from Our World in Data.
    Parses dates and handles initial data cleaning.
    """
    df = pd.read_csv(
        DATA_URL,
        usecols=lambda col: col in COLUMNS_TO_USE,
        parse_dates=["date"],
    )

    # Sort chronologically for time-series operations
    df = df.sort_values(by=["location", "date"]).reset_index(drop=True)

    # Fill NaNs for key metrics with 0 for cumulative metrics or preserve where appropriate
    numeric_cols = [
        "total_cases",
        "new_cases",
        "new_cases_smoothed",
        "total_deaths",
        "new_deaths",
        "new_deaths_smoothed",
        "total_vaccinations",
        "people_vaccinated",
        "people_fully_vaccinated",
        "total_boosters",
    ]
    for col in numeric_cols:
        if col in df.columns:
            df[col] = df[col].fillna(0)

    return df
