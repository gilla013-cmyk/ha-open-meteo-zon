"""Rekenwerk zonder Home Assistant: los te testen."""

from __future__ import annotations

MAX_VLAKKEN = 3


def azimut_naar_open_meteo(kompas: float) -> float:
    """Kompasrichting (0 = noord, 90 = oost, 180 = zuid, 270 = west) naar Open-Meteo (0 = zuid, -90 = oost, 90 = west)."""
    return (float(kompas) % 360) - 180


def vlakken_uit_config(cfg: dict) -> list[tuple[float, float, float]]:
    """(helling, kompasrichting, kWp) per dakvlak met kWp > 0."""
    vlakken = []
    for i in range(1, MAX_VLAKKEN + 1):
        kwp = float(cfg.get(f"kwp_{i}", 0) or 0)
        if kwp > 0:
            vlakken.append((float(cfg.get(f"tilt_{i}", 30)), float(cfg.get(f"azimuth_{i}", 180)), kwp))
    return vlakken


def combineer(antwoorden: list[dict], kwp: list[float], rendement: float) -> list[tuple[int, float]]:
    """API-antwoorden (een per vlak) naar [(begin van het uur, kWh)], oplopend.

    Open-Meteo geeft instraling als gemiddelde over het voorgaande uur: de waarde op tijdstip t
    hoort bij het uur t-3600 .. t. Een uur waarin een vlak geen getal heeft, valt weg.
    """
    som: dict[int, float] = {}
    ongeldig: set[int] = set()
    for antwoord, p in zip(antwoorden, kwp):
        uurlijks = antwoord["hourly"]
        for t, gti in zip(uurlijks["time"], uurlijks["global_tilted_irradiance"]):
            begin = int(t) - 3600
            if not isinstance(gti, (int, float)):
                ongeldig.add(begin)
                continue
            # W/m2 x kWp / 1000 W/m2 (STC) = kW gedurende een uur = kWh
            som[begin] = som.get(begin, 0.0) + max(gti, 0) * p * rendement / 1000
    return [(b, round(v, 4)) for b, v in sorted(som.items()) if b not in ongeldig]


def samenvatting(uren: list[tuple[int, float]], nu: float, vandaag: float, morgen: float, overmorgen: float) -> dict:
    """Waarden voor de sensoren. vandaag/morgen/overmorgen: begin van die lokale dag als timestamp."""
    w = {"power_now": 0.0, "energy_today": 0.0, "energy_tomorrow": 0.0,
         "energy_remaining_today": 0.0, "energy_current_hour": 0.0, "energy_next_hour": 0.0}
    for begin, kwh in uren:
        # vermogen nu: recht interpoleren tussen de middens van twee uren
        afstand = abs(nu - begin - 1800) / 3600
        if afstand < 1:
            w["power_now"] += kwh * (1 - afstand) * 1000
        if vandaag <= begin < morgen:
            w["energy_today"] += kwh
        elif morgen <= begin < overmorgen:
            w["energy_tomorrow"] += kwh
        if begin <= nu < begin + 3600:
            w["energy_current_hour"] = kwh
            if begin < morgen:
                w["energy_remaining_today"] += kwh * (1 - (nu - begin) / 3600)
        elif nu < begin < morgen:
            w["energy_remaining_today"] += kwh
        if begin <= nu + 3600 < begin + 3600:
            w["energy_next_hour"] = kwh
    w["power_now"] = round(w["power_now"])
    for k in ("energy_today", "energy_tomorrow", "energy_remaining_today"):
        w[k] = round(w[k], 2)
    for k in ("energy_current_hour", "energy_next_hour"):
        w[k] = round(w[k], 3)
    return w
