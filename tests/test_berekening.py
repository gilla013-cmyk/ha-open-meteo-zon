"""Rekenwerk testen zonder Home Assistant: python -m pytest tests -q"""

import importlib.util
from pathlib import Path

_pad = Path(__file__).parents[1] / "custom_components" / "open_meteo_zon" / "berekening.py"
_spec = importlib.util.spec_from_file_location("berekening", _pad)
b = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(b)

DAG = 86400
V = 1_700_006_400  # een middernacht (UTC) als 'vandaag'


def test_azimut():
    assert b.azimut_naar_open_meteo(180) == 0
    assert b.azimut_naar_open_meteo(90) == -90
    assert b.azimut_naar_open_meteo(270) == 90
    assert b.azimut_naar_open_meteo(0) == -180
    assert b.azimut_naar_open_meteo(360) == -180


def test_vlakken_alleen_met_kwp():
    cfg = {"tilt_1": 10, "azimuth_1": 90, "kwp_1": 2.5, "kwp_2": 0, "tilt_3": 35, "azimuth_3": 180, "kwp_3": 1}
    assert b.vlakken_uit_config(cfg) == [(10.0, 90.0, 2.5), (35.0, 180.0, 1.0)]
    assert b.vlakken_uit_config({}) == []


def test_combineer_twee_vlakken_en_uurverschuiving():
    oost = {"hourly": {"time": [V + 3600, V + 7200, V + 10800], "global_tilted_irradiance": [100, 200, None]}}
    west = {"hourly": {"time": [V + 3600, V + 7200, V + 10800], "global_tilted_irradiance": [300, 0, 50]}}
    uren = b.combineer([oost, west], [2.0, 1.0], 0.9)
    # waarde op t hoort bij het uur dat op t-3600 begint; uur met None valt weg
    assert uren == [(V, round((100 * 2 + 300 * 1) * 0.9 / 1000, 4)), (V + 3600, round(200 * 2 * 0.9 / 1000, 4))]


def test_combineer_negatief_telt_als_nul():
    a = {"hourly": {"time": [V + 3600], "global_tilted_irradiance": [-5]}}
    assert b.combineer([a], [1.0], 1.0) == [(V, 0.0)]


def _uren():
    # 3 dagen, 1 kWh per uur tussen 8 en 16 uur
    return [(V + d * DAG + h * 3600, 1.0 if 8 <= h < 16 else 0.0) for d in range(3) for h in range(24)]


def test_samenvatting_dagen_en_rest():
    nu = V + 10 * 3600 + 900  # 10:15
    w = b.samenvatting(_uren(), nu, V, V + DAG, V + 2 * DAG)
    assert w["energy_today"] == 8
    assert w["energy_tomorrow"] == 8
    assert w["energy_remaining_today"] == 5.75  # 0,75 van 10-11 plus 11..16
    assert w["energy_current_hour"] == 1
    assert w["energy_next_hour"] == 1


def test_vermogen_nu_interpoleert():
    uren = [(V, 0.0), (V + 3600, 2.0)]
    # midden van het eerste uur: 0 W; precies op de grens: half-half = 1000 W; midden tweede uur: 2000 W
    assert b.samenvatting(uren, V + 1800, V, V + DAG, V + 2 * DAG)["power_now"] == 0
    assert b.samenvatting(uren, V + 3600, V, V + DAG, V + 2 * DAG)["power_now"] == 1000
    assert b.samenvatting(uren, V + 5400, V, V + DAG, V + 2 * DAG)["power_now"] == 2000


def test_samenvatting_zonder_data():
    w = b.samenvatting([], V, V, V + DAG, V + 2 * DAG)
    assert all(v == 0 for v in w.values())
