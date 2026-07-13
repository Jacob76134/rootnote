"""Shared widget utilities."""
from __future__ import annotations


def fmt_ms(ms: int) -> str:
    """Format milliseconds as M:SS."""
    s = ms // 1000
    return f"{s // 60}:{s % 60:02d}"
