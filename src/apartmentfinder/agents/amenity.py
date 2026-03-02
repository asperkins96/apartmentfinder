from __future__ import annotations

POSITIVE = [
    "in-unit washer",
    "in unit washer",
    "washer/dryer in unit",
    "laundry in unit",
    "in-unit w/d",
    "in unit w/d",
    "private washer",
]
NEGATIVE = [
    "laundry in building",
    "shared laundry",
    "common laundry",
    "laundromat",
    "no laundry",
]


def detect_in_unit_wd(text: str | None) -> tuple[bool | None, float | None]:
    if not text:
        return None, None

    lower = text.lower()
    pos_hits = sum(1 for phrase in POSITIVE if phrase in lower)
    neg_hits = sum(1 for phrase in NEGATIVE if phrase in lower)

    if pos_hits == 0 and neg_hits == 0:
        return None, 0.0
    if pos_hits > neg_hits:
        confidence = min(1.0, 0.6 + 0.1 * (pos_hits - neg_hits))
        return True, confidence
    if neg_hits > pos_hits:
        confidence = min(1.0, 0.6 + 0.1 * (neg_hits - pos_hits))
        return False, confidence
    return None, 0.5
