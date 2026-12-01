from dataclasses import dataclass


@dataclass(frozen=True)
class Quote:
    text: str
    author: str
    tags: tuple[str, ...]


class DetectiveError(Exception):
    """Something went wrong. The message is safe to show: it never includes state values."""
