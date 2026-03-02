from __future__ import annotations

from apartmentfinder.config import settings
from apartmentfinder.models import Listing


def score_listing(listing: Listing) -> tuple[float, str | None]:
    score = 0.0
    reason = None

    if listing.neighborhood:
        n = listing.neighborhood.lower()
        if any(target in n for target in settings.neighborhoods):
            score += 20

    if listing.bedrooms is not None:
        if listing.bedrooms >= settings.min_bedrooms:
            score += 25
        else:
            reason = f"Bedrooms below minimum ({listing.bedrooms} < {settings.min_bedrooms})"
            return 10.0, reason

    if listing.has_in_unit_wd is True:
        score += 30
    elif listing.has_in_unit_wd is False:
        reason = "No in-unit washer/dryer"
        return 5.0, reason

    if listing.station_distance_miles is not None:
        if listing.station_distance_miles <= settings.max_walk_miles:
            score += 20
        else:
            score -= 10

    if listing.rent is not None:
        if listing.rent <= 4200:
            score += 10
        elif listing.rent >= 6000:
            score -= 10

    return max(0.0, min(100.0, score)), reason
