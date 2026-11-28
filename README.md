# Internet Access in Brazil 🇧🇷 — Data Pipeline & Power BI Dashboard

How connected are Brazilian homes, and where is the digital divide?
This project extracts official open data from **IBGE** (Brazilian Institute of Geography and Statistics),
cleans it with **Python**, analyzes it with **SQL** and presents it in a **Power BI** dashboard.

![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-150458?logo=pandas&logoColor=white)
![SQLite](https://img.shields.io/badge/SQL-003B57?logo=sqlite&logoColor=white)
![Power BI](https://img.shields.io/badge/Power_BI-F2C811?logo=powerbi&logoColor=black)
![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-2088FF?logo=githubactions&logoColor=white)

## Key findings

- **86.4%** of Brazilian households had a home internet connection in the 2022 Census, but **9.9 million** households were still offline.
- **Regional gap:** Centro-Oeste (89.6%) and Sul (89.5%) lead; Norte (79.8%) and Nordeste (81.3%) are behind.
- **43% of municipalities in the Norte region** have less than 70% of households connected, against 3% in the Sul.
- The least connected towns with 5,000+ households are in the Amazon: Santo Antônio do Içá (AM, 38.4%) and Melgaço (PA, 39.1%).
- **The urban–rural gap is closing fast:** internet use in rural areas went from 33.9% (2016) to 76.6% (2023), cutting the gap with cities from 37.5 to 13.0 percentage points.
- Nordeste and Norte grew the most: about **+30 percentage points** in internet users between 2016 and 2023.

## Dashboard

> Screenshots: see [`screenshots/`](screenshots/) · How it is built: [`powerbi/README.md`](powerbi/README.md)

## How it works

```
IBGE API ──> src/etl.py (Python + pandas) ──> data/processed/*.csv ──> Power BI
                                         └──> data/internet_brazil.db ──> sql/analysis.sql
```

| Step | What happens |
| --- | --- |
| **Extract** | Calls the [IBGE Aggregates API](https://servicodados.ibge.gov.br/api/docs/agregados?versao=3): Census 2022 table 9936 (households by home internet connection) and SDG indicator 17.8.1, table 4752 (% of people aged 10+ who used the internet, 2016–2023). |
| **Transform** | Flattens the JSON, pivots categories into columns, computes the % connected, adds state and region to each of the 5,570 municipalities. |
| **Load** | Writes clean CSV files for Power BI and a SQLite database for SQL analysis. |
| **Test** | Unit tests for the transform step run on GitHub Actions on every push, plus a monthly run against the live API. |

## Run it

```bash
pip install -r requirements.txt
python src/etl.py                                   # download and process the data
pytest -q                                           # run the tests
sqlite3 data/internet_brazil.db < sql/analysis.sql  # run the SQL analysis
```

## Project structure

```
├── src/etl.py              # extract, transform, load
├── sql/analysis.sql        # 7 analysis queries (rankings, gaps, trends)
├── tests/                  # unit tests (offline)
├── data/processed/         # clean CSV files used by the dashboard
├── powerbi/                # data model, DAX measures and page layout
└── .github/workflows/      # CI with GitHub Actions
```

## Data source

IBGE — Censo Demográfico 2022 and Objetivos de Desenvolvimento Sustentável (indicator 17.8.1), via the public IBGE Aggregates API.

---

Made by [Gustavo Nadalini Abreu](https://github.com/Gustavonabreu)
