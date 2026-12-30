"""Was today's video of a slot lost to a song claim?

YouTube blocks a Short of more than a minute in every country when it finds a song in it (30 Dec 2026:
6niARFJZdX8 went up, the run was green, and nobody could watch it). TikTok calls such a sound "original
sound", so this cannot be seen before the upload. The retry run comes 90 minutes later: by then the claim
is visible, and the slot gets one other clip. Any doubt (no key, no answer, video not listed) means
"not lost": nothing is done, exactly as before.
"""
import json
import logging
import os
import time
import urllib.parse
import urllib.request
from typing import Optional

logger = logging.getLogger(__name__)


def _ask(video_id: str, key: str) -> list:
    url = "https://www.googleapis.com/youtube/v3/videos?" + urllib.parse.urlencode(
        {"part": "contentDetails", "id": video_id, "key": key})
    with urllib.request.urlopen(url, timeout=20) as r:
        return json.load(r).get("items") or []


def lost_at_home(video_id: Optional[str], home: str = "US") -> Optional[str]:
    """A short reason when viewers in the channel's own country cannot watch the video, else None."""
    key = os.environ.get("YT_API_KEY")
    if not key or not video_id:
        return None
    for attempt in range(3):
        try:
            items = _ask(video_id, key)
            break
        except Exception as exc:  # noqa: BLE001 - never print the message, the address holds the key
            logger.warning("blocked check: YouTube did not answer (%s)", type(exc).__name__)
            time.sleep(2 * attempt)
    else:
        return None
    if not items:
        return None
    rule = (items[0].get("contentDetails") or {}).get("regionRestriction") or {}
    blocked, allowed = rule.get("blocked") or [], rule.get("allowed")
    if home in blocked:
        return f"blocked in {len(blocked)} countries, {home} among them"
    if allowed is not None and home not in allowed:
        return f"allowed in {len(allowed)} countries only, not in {home}"
    return None
