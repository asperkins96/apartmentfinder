from __future__ import annotations

from datetime import datetime
from pathlib import Path

from sqlalchemy import select

from apartmentfinder.config import settings
from apartmentfinder.models import Listing


def build_digest(session, output_file: Path | None = None) -> Path:
    output = output_file or settings.digest_output
    output.parent.mkdir(parents=True, exist_ok=True)

    listings = session.scalars(
        select(Listing)
        .where(Listing.discarded.is_(False), Listing.score.is_not(None), Listing.score >= settings.min_score_for_digest)
        .order_by(Listing.score.desc(), Listing.created_at.desc())
        .limit(25)
    ).all()

    lines = [
        f"# Apartment Digest - {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        "",
        f"Top matches: {len(listings)}",
        "",
    ]

    for idx, listing in enumerate(listings, start=1):
        lines.append(f"## {idx}. {listing.title or 'Untitled listing'}")
        lines.append(f"- Score: {listing.score:.1f}")
        lines.append(f"- Rent: ${listing.rent:,}" if listing.rent else "- Rent: unknown")
        lines.append(f"- Beds/Baths: {listing.bedrooms or '?'} / {listing.bathrooms or '?'}")
        lines.append(f"- Neighborhood: {listing.neighborhood or 'unknown'}")
        if listing.nearest_station and listing.station_distance_miles is not None:
            lines.append(
                f"- Transit: {listing.nearest_station} ({listing.station_distance_miles:.2f} mi walk proxy)"
            )
        lines.append(f"- In-unit W/D: {listing.has_in_unit_wd} (confidence {listing.wd_confidence})")
        lines.append(f"- URL: {listing.source_url or 'n/a'}")
        lines.append("")

    output.write_text("\n".join(lines), encoding="utf-8")
    return output
