from __future__ import annotations

import re

from sqlalchemy import select

from apartmentfinder.agents.amenity import detect_in_unit_wd
from apartmentfinder.agents.dedupe import find_duplicate
from apartmentfinder.agents.geocode import geocode_nyc
from apartmentfinder.agents.scorer import score_listing
from apartmentfinder.agents.transit import nearest_station
from apartmentfinder.config import settings
from apartmentfinder.models import Listing

RE_ADDRESS = re.compile(
    r"(\d{2,5}\s+[A-Za-z0-9.'\- ]+\s(?:Street|St|Avenue|Ave|Road|Rd|Boulevard|Blvd|Place|Pl)\b)",
    re.IGNORECASE,
)


def enrich_listing(session, listing: Listing) -> Listing:
    text = " ".join([listing.title or "", listing.description or ""])

    if not listing.address:
        m = RE_ADDRESS.search(text)
        if m:
            listing.address = m.group(1).strip()

    if not listing.neighborhood and text:
        lower = text.lower()
        for neighborhood in settings.neighborhoods:
            if neighborhood in lower:
                listing.neighborhood = neighborhood
                break

    wd, conf = detect_in_unit_wd(text)
    listing.has_in_unit_wd = wd
    listing.wd_confidence = conf

    if listing.address and (listing.latitude is None or listing.longitude is None):
        try:
            lat, lon = geocode_nyc(listing.address)
            listing.latitude, listing.longitude = lat, lon
        except Exception:
            pass

    if listing.latitude is not None and listing.longitude is not None:
        station_name, dist = nearest_station(session, listing.latitude, listing.longitude)
        listing.nearest_station = station_name
        listing.station_distance_miles = dist

    duplicate = find_duplicate(session, listing)
    if duplicate:
        listing.discarded = True
        listing.discard_reason = f"Duplicate of listing {duplicate.id}"

    score, reason = score_listing(listing)
    listing.score = score
    if reason and not listing.discarded:
        listing.discarded = True
        listing.discard_reason = reason

    return listing


def process_unscored(session) -> int:
    listings = session.scalars(select(Listing).where(Listing.score.is_(None))).all()
    for listing in listings:
        enrich_listing(session, listing)
    return len(listings)
