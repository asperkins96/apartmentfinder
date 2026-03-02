from __future__ import annotations

import csv
import math
from pathlib import Path

from sqlalchemy import select

from apartmentfinder.models import Station


def haversine_miles(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 3958.8
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(dlon / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return r * c


def load_stations_csv(session, csv_path: Path) -> int:
    if not csv_path.exists():
        return 0

    rows = list(csv.DictReader(csv_path.open("r", encoding="utf-8")))
    added = 0
    for row in rows:
        name = row.get("name") or row.get("station") or row.get("Station Name")
        lat = row.get("latitude") or row.get("lat") or row.get("GTFS Latitude")
        lon = row.get("longitude") or row.get("lon") or row.get("GTFS Longitude")
        if not name or not lat or not lon:
            continue
        session.add(Station(name=name.strip(), latitude=float(lat), longitude=float(lon)))
        added += 1
    return added


def nearest_station(session, lat: float, lon: float) -> tuple[str | None, float | None]:
    stations = session.scalars(select(Station)).all()
    if not stations:
        return None, None
    nearest = min(stations, key=lambda s: haversine_miles(lat, lon, s.latitude, s.longitude))
    dist = haversine_miles(lat, lon, nearest.latitude, nearest.longitude)
    return nearest.name, dist
