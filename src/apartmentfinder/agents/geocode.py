from __future__ import annotations

from typing import Any

import requests


def geocode_nyc(address: str) -> tuple[float | None, float | None]:
    if not address:
        return None, None
    query = f"{address}, New York, NY"
    response = requests.get(
        "https://nominatim.openstreetmap.org/search",
        params={"q": query, "format": "json", "limit": 1},
        headers={"User-Agent": "apartmentfinder-bot/0.1"},
        timeout=10,
    )
    response.raise_for_status()
    data: list[dict[str, Any]] = response.json()
    if not data:
        return None, None
    item = data[0]
    return float(item["lat"]), float(item["lon"])
