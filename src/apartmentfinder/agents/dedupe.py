from __future__ import annotations

from rapidfuzz import fuzz
from sqlalchemy import select

from apartmentfinder.models import Listing


def find_duplicate(session, candidate: Listing) -> Listing | None:
    if candidate.source_url:
        same_url = session.scalar(select(Listing).where(Listing.source_url == candidate.source_url, Listing.id != candidate.id))
        if same_url:
            return same_url

    if candidate.address:
        listings = session.scalars(select(Listing).where(Listing.id != candidate.id)).all()
        for listing in listings:
            if not listing.address:
                continue
            score = fuzz.ratio(candidate.address.lower(), listing.address.lower())
            if score >= 95:
                return listing
    return None
