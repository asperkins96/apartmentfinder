from __future__ import annotations

import imaplib
from email import policy
from email.parser import BytesParser
from pathlib import Path

from sqlalchemy import select

from apartmentfinder.agents.parser import parse_email_file
from apartmentfinder.config import settings
from apartmentfinder.models import Listing, ListingImage


def ingest_eml_file(session, path: Path) -> Listing | None:
    parsed = parse_email_file(path)
    message_id = parsed.get("source_message_id")

    if message_id:
        existing = session.scalar(select(Listing).where(Listing.source_message_id == message_id))
        if existing:
            return None

    listing = Listing(
        source=parsed["source"],
        source_message_id=message_id,
        source_url=parsed.get("source_url"),
        title=parsed.get("title"),
        description=parsed.get("description"),
        rent=parsed.get("rent"),
        bedrooms=parsed.get("bedrooms"),
        bathrooms=parsed.get("bathrooms"),
    )
    session.add(listing)
    session.flush()

    for image_url in parsed.get("image_urls", []):
        session.add(ListingImage(listing_id=listing.id, image_url=image_url))

    return listing


def ingest_maildir(session, folder: Path) -> int:
    folder.mkdir(parents=True, exist_ok=True)
    count = 0
    for path in sorted(folder.glob("*.eml")):
        listing = ingest_eml_file(session, path)
        if listing is not None:
            count += 1
    return count


def ingest_from_imap_to_dir(output_dir: Path) -> int:
    if not settings.imap_host or not settings.imap_username or not settings.imap_password:
        return 0

    output_dir.mkdir(parents=True, exist_ok=True)
    mail = imaplib.IMAP4_SSL(settings.imap_host, settings.imap_port)
    mail.login(settings.imap_username, settings.imap_password)

    select_status, _ = mail.select(settings.imap_folder)
    if select_status != "OK":
        mail.logout()
        return 0

    status, data = mail.search(None, "UNSEEN")
    if status != "OK":
        mail.logout()
        return 0

    ids = data[0].split()
    pulled = 0
    for msg_id in ids:
        status, msg_data = mail.fetch(msg_id, "(RFC822)")
        if status != "OK" or not msg_data or not isinstance(msg_data[0], tuple):
            continue
        raw = msg_data[0][1]
        msg = BytesParser(policy=policy.default).parsebytes(raw)
        message_id = str(msg.get("Message-ID", msg_id.decode())).strip("<>").replace("/", "_")
        path = output_dir / f"{message_id}.eml"
        if not path.exists():
            path.write_bytes(raw)
            pulled += 1
        mail.store(msg_id, "+FLAGS", "\\Seen")

    mail.logout()
    return pulled
