# Power BI dashboard

The dashboard reads the CSV files in `data/processed/`.

## Data model

| Table | Grain | Used for |
| --- | --- | --- |
| `households_internet_municipality` | 1 row per municipality (5,570) | Map, rankings, slicers |
| `households_internet_state` | 1 row per state (27) | State map and ranking |
| `internet_users_trend` | 1 row per year × region × area × sex | Trend lines 2016–2023 |

Calculated column on `households_internet_municipality` (Data category: **Place**):

```DAX
Location = households_internet_municipality[place_name] & ", " & households_internet_municipality[state] & ", Brazil"
```

## DAX measures

```DAX
Households = SUM ( households_internet_municipality[total] )

Households with Internet = SUM ( households_internet_municipality[with_internet] )

Households without Internet = SUM ( households_internet_municipality[without_internet] )

% with Internet = DIVIDE ( [Households with Internet], [Households] )

Municipalities below 70% =
COUNTROWS (
    FILTER ( households_internet_municipality, households_internet_municipality[pct_with_internet] < 70 )
)
```

## Pages

1. **Overview**: KPI cards (% with internet, households without internet), map by state, bar chart by region.
2. **Municipalities**: municipality map colored by `% with Internet`, top 10 least connected table, region and state slicers.
3. **Trend 2016–2023**: line chart urban vs rural, line chart by region, slicer by sex.

Screenshots of each page go in `../screenshots/`.
