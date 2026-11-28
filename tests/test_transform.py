"""Offline tests for the transform step, using a small sample of the IBGE API format."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from etl import census_table, sdg_table, to_long  # noqa: E402


def census_payload():
    def series(category, value):
        return {
            "classificacoes": [
                {"id": "2072", "nome": "Internet", "categoria": {category: "x"}},
                {"id": "63", "nome": "Condição", "categoria": {"95826": "Total"}},
                {"id": "125", "nome": "Tipo", "categoria": {"2932": "Total"}},
            ],
            "series": [
                {
                    "localidade": {"id": "4105805", "nivel": {"id": "N6", "nome": "Município"},
                                   "nome": "Colombo - PR"},
                    "serie": {"2022": value},
                }
            ],
        }

    return [{"id": "381", "resultados": [series("77584", "1000"), series("77585", "900"),
                                         series("77586", "100")]}]


def test_census_table_computes_share_and_location():
    df = census_table(to_long(census_payload()))
    row = df.iloc[0]
    assert row["place_name"] == "Colombo"
    assert row["state"] == "PR"
    assert row["region"] == "Sul"
    assert row["total"] == 1000
    assert row["with_internet"] == 900
    assert row["pct_with_internet"] == 90.0


def test_sdg_table_maps_labels_and_drops_missing_years():
    payload = [{
        "id": "5000",
        "resultados": [{
            "classificacoes": [
                {"id": "1", "nome": "Situação", "categoria": {"2": "Rural"}},
                {"id": "2", "nome": "Sexo", "categoria": {"5": "Mulheres"}},
            ],
            "series": [{
                "localidade": {"id": "4", "nivel": {"id": "N2", "nome": "Grande Região"},
                               "nome": "Sul"},
                "serie": {"2022": "70.5", "2023": "..."},
            }],
        }],
    }]
    df = sdg_table(to_long(payload))
    assert len(df) == 1
    assert df.iloc[0].to_dict() == {
        "year": 2022, "region": "Sul", "area": "Rural", "sex": "Women",
        "pct_internet_users": 70.5,
    }
