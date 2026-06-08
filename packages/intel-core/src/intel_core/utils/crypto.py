"""Cryptographic utilities — hashing, chain verification, ID generation."""

from __future__ import annotations

import hashlib
import uuid


def generate_id(prefix: str = "") -> str:
    """Generate a unique ID with optional prefix.

    Example: generate_id("strat") → "strat_a1b2c3d4..."
    """
    short_id = uuid.uuid4().hex[:12]
    if prefix:
        return f"{prefix}_{short_id}"
    return short_id


def compute_hash(content: str) -> str:
    """Compute SHA-256 hash of content."""
    return hashlib.sha256(content.encode()).hexdigest()


def verify_chain(events: list[dict]) -> bool:
    """Verify integrity of a hash-chained audit trail.

    Each event should have event_hash = SHA256(event_content + previous_event_hash).
    """
    prev_hash = ""
    for event in events:
        expected = event.get("event_hash", "")
        content = (
            f"{event.get('event_id', '')}:{event.get('principal_id', '')}:"
            f"{event.get('action', '')}:{event.get('resource_type', '')}:"
            f"{event.get('resource_id', '')}:{prev_hash}:"
            f"{event.get('created_at', '')}"
        )
        actual = hashlib.sha256(content.encode()).hexdigest()
        if actual != expected:
            return False
        prev_hash = expected
    return True
