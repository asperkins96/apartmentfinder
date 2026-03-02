from __future__ import annotations

import email
import re
from email.message import Message
from pathlib import Path

from bs4 import BeautifulSoup

RE_RENT = re.compile(r"\$\s?([0-9][0-9,]{2,})")
RE_BEDS = re.compile(r"(\d+(?:\.\d+)?)\s*(?:bed|br|bedroom)", re.IGNORECASE)
RE_BATHS = re.compile(r"(\d+(?:\.\d+)?)\s*(?:bath)", re.IGNORECASE)
RE_URL = re.compile(r"https?://[^\s\]\)\">]+")


def _extract_body(msg: Message) -> str:
    if msg.is_multipart():
        parts: list[str] = []
        for part in msg.walk():
            ctype = part.get_content_type()
            if ctype not in {"text/plain", "text/html"}:
                continue
            payload = part.get_payload(decode=True)
            if payload is None:
                continue
            charset = part.get_content_charset() or "utf-8"
            try:
                parts.append(payload.decode(charset, errors="replace"))
            except LookupError:
                parts.append(payload.decode("utf-8", errors="replace"))
        return "\n".join(parts)
    payload = msg.get_payload(decode=True)
    if payload is None:
        return ""
    charset = msg.get_content_charset() or "utf-8"
    return payload.decode(charset, errors="replace")


def _clean_text(content: str) -> str:
    if "<html" in content.lower():
        soup = BeautifulSoup(content, "html.parser")
        return soup.get_text(" ", strip=True)
    return content


def parse_email_file(path: Path) -> dict:
    raw = path.read_bytes()
    msg = email.message_from_bytes(raw)

    subject = msg.get("Subject", "")
    message_id = msg.get("Message-ID", "")
    body = _clean_text(_extract_body(msg))

    title = subject.strip() if subject else None
    combined = f"{subject}\n{body}"

    rent = None
    m_rent = RE_RENT.search(combined)
    if m_rent:
        rent = int(m_rent.group(1).replace(",", ""))

    bedrooms = None
    m_bed = RE_BEDS.search(combined)
    if m_bed:
        bedrooms = float(m_bed.group(1))

    bathrooms = None
    m_bath = RE_BATHS.search(combined)
    if m_bath:
        bathrooms = float(m_bath.group(1))

    urls = list(dict.fromkeys(RE_URL.findall(combined)))
    image_urls = [u for u in urls if any(ext in u.lower() for ext in [".jpg", ".jpeg", ".png", ".webp"])]

    source_url = None
    for url in urls:
        if any(host in url for host in ["streeteasy", "zillow", "renthop", "realtor"]):
            source_url = url
            break
    if source_url is None and urls:
        source_url = urls[0]

    return {
        "source": "email",
        "source_message_id": message_id or None,
        "source_url": source_url,
        "title": title,
        "description": body[:12000] if body else None,
        "rent": rent,
        "bedrooms": bedrooms,
        "bathrooms": bathrooms,
        "image_urls": image_urls,
    }
