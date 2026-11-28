"""ETL pipeline: internet access in Brazil (IBGE open data).

Extract  -> IBGE Aggregates API (Census 2022 + SDG indicator 17.8.1)
Transform -> tidy tables with pandas (one row per place / year)
Load      -> CSV files for Power BI + a SQLite database for SQL analysis

Usage:
    python src/etl.py
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd
import requests

API = "https://servicodados.ibge.gov.br/api/v3/agregados"
ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
OUT_DIR = ROOT / "data" / "processed"
DB_PATH = ROOT / "data" / "internet_brazil.db"

# State code (first 2 digits of the IBGE code) -> (abbreviation, region)
STATES = {
    "11": ("RO", "Norte"), "12": ("AC", "Norte"), "13": ("AM", "Norte"),
    "14": ("RR", "Norte"), "15": ("PA", "Norte"), "16": ("AP", "Norte"),
    "17": ("TO", "Norte"), "21": ("MA", "Nordeste"), "22": ("PI", "Nordeste"),
    "23": ("CE", "Nordeste"), "24": ("RN", "Nordeste"), "25": ("PB", "Nordeste"),
    "26": ("PE", "Nordeste"), "27": ("AL", "Nordeste"), "28": ("SE", "Nordeste"),
    "29": ("BA", "Nordeste"), "31": ("MG", "Sudeste"), "32": ("ES", "Sudeste"),
    "33": ("RJ", "Sudeste"), "35": ("SP", "Sudeste"), "41": ("PR", "Sul"),
    "42": ("SC", "Sul"), "43": ("RS", "Sul"), "50": ("MS", "Centro-Oeste"),
    "51": ("MT", "Centro-Oeste"), "52": ("GO", "Centro-Oeste"),
    "53": ("DF", "Centro-Oeste"),
}

# Census 2022, table 9936: occupied households by home internet connection
CENSUS_TABLE = "9936"
CENSUS_VARIABLE = "381"  # number of households
INTERNET_CATEGORIES = {"77584": "total", "77585": "with_internet", "77586": "without_internet"}
CENSUS_FILTER = "2072[77584,77585,77586]|63[95826]|125[2932]"

# SDG indicator 17.8.1, table 4752: % of people aged 10+ who used the internet
SDG_TABLE = "4752"
SDG_VARIABLE = "5000"  # percentage
SDG_FILTER = "1[6795,1,2]|2[6794,4,5]"


# --------------------------------------------------------------------------- #
# Extract
# --------------------------------------------------------------------------- #
def fetch(table: str, period: str, variable: str, level: str, classification: str) -> list:
    """Call the IBGE Aggregates API and return the JSON response."""
    url = f"{API}/{table}/periodos/{period}/variaveis/{variable}"
    params = {"localidades": f"{level}[all]", "classificacao": classification}
    response = requests.get(url, params=params, timeout=300)
    response.raise_for_status()
    return response.json()


# --------------------------------------------------------------------------- #
# Transform
# --------------------------------------------------------------------------- #
def to_long(payload: list) -> pd.DataFrame:
    """Flatten an IBGE API response into one row per place, category and period."""
    rows = []
    for variable in payload:
        for result in variable["resultados"]:
            categories = {
                c["id"]: next(iter(c["categoria"].keys())) for c in result["classificacoes"]
            }
            for serie in result["series"]:
                place = serie["localidade"]
                for period, value in serie["serie"].items():
                    rows.append(
                        {
                            "place_id": place["id"],
                            "place_name": place["nome"],
                            "level": place["nivel"]["id"],
                            "period": int(period),
                            "value": pd.to_numeric(value, errors="coerce"),
                            **{f"class_{k}": v for k, v in categories.items()},
                        }
                    )
    return pd.DataFrame(rows)


def census_table(long_df: pd.DataFrame) -> pd.DataFrame:
    """One row per place with households with/without internet and the % connected."""
    df = long_df.copy()
    df["category"] = df["class_2072"].map(INTERNET_CATEGORIES)
    wide = (
        df.pivot_table(
            index=["place_id", "place_name", "level"],
            columns="category",
            values="value",
            aggfunc="sum",
        )
        .reset_index()
        .rename_axis(columns=None)
    )
    wide = wide.dropna(subset=["total"])
    wide["pct_with_internet"] = (wide["with_internet"] / wide["total"] * 100).round(2)

    state_code = wide["place_id"].str[:2]
    wide["state"] = state_code.map(lambda c: STATES.get(c, (None, None))[0])
    wide["region"] = state_code.map(lambda c: STATES.get(c, (None, None))[1])
    # Municipality names come as "Colombo - PR": keep only the city name
    wide["place_name"] = wide["place_name"].str.replace(r"\s-\s[A-Z]{2}$", "", regex=True)

    for col in ["total", "with_internet", "without_internet"]:
        wide[col] = wide[col].astype("Int64")
    columns = ["place_id", "place_name", "state", "region", "total",
               "with_internet", "without_internet", "pct_with_internet"]
    return wide[columns].sort_values("place_id").reset_index(drop=True)


def sdg_table(long_df: pd.DataFrame) -> pd.DataFrame:
    """Time series of % internet users by region, area (urban/rural) and sex."""
    area = {"6795": "Total", "1": "Urban", "2": "Rural"}
    sex = {"6794": "Total", "4": "Men", "5": "Women"}
    df = long_df.rename(columns={"place_name": "region", "period": "year",
                                 "value": "pct_internet_users"})
    df["area"] = df["class_1"].map(area)
    df["sex"] = df["class_2"].map(sex)
    df = df.dropna(subset=["pct_internet_users"])
    columns = ["year", "region", "area", "sex", "pct_internet_users"]
    return df[columns].sort_values(["region", "area", "sex", "year"]).reset_index(drop=True)


# --------------------------------------------------------------------------- #
# Load
# --------------------------------------------------------------------------- #
def load(tables: dict[str, pd.DataFrame]) -> None:
    """Write each table to CSV (for Power BI) and to SQLite (for SQL analysis)."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as conn:
        for name, df in tables.items():
            df.to_csv(OUT_DIR / f"{name}.csv", index=False, encoding="utf-8")
            df.to_sql(name, conn, if_exists="replace", index=False)
            print(f"  {name}: {len(df):,} rows")


def main() -> None:
    print("Extracting from the IBGE API...")
    levels = {"municipality": "N6", "state": "N3", "region": "N2", "country": "N1"}
    census = {
        name: census_table(to_long(fetch(CENSUS_TABLE, "2022", CENSUS_VARIABLE, lvl, CENSUS_FILTER)))
        for name, lvl in levels.items()
    }
    sdg = sdg_table(to_long(fetch(SDG_TABLE, "all", SDG_VARIABLE, "N2", SDG_FILTER)))
    sdg_br = sdg_table(to_long(fetch(SDG_TABLE, "all", SDG_VARIABLE, "N1", SDG_FILTER)))

    print("Loading...")
    load(
        {
            "households_internet_municipality": census["municipality"],
            "households_internet_state": census["state"],
            "households_internet_region": census["region"],
            "households_internet_brazil": census["country"],
            "internet_users_trend": pd.concat([sdg_br, sdg], ignore_index=True),
        }
    )
    print(f"Done. CSVs in {OUT_DIR.relative_to(ROOT)}, database in {DB_PATH.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
