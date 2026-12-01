"""Case 1: the JSON requests behind infinite scroll. See case 1 in FINDINGS.md."""

from .client import PoliteClient
from .models import DetectiveError, Quote


def fetch_scroll(client: PoliteClient, max_pages: int = 50) -> list[Quote]:
    quotes: list[Quote] = []
    for page in range(1, max_pages + 1):
        # Experiments 1-2: a plain GET is enough, with no cookies or special headers.
        response = client.request("GET", "/api/quotes", params={"page": page})
        try:
            data = response.json()
        except ValueError as error:
            raise DetectiveError("The scroll response wasn't valid JSON") from error

        quotes.extend(_parse_quote(item) for item in _field(data, "quotes", list))

        # Experiments 4 and 6: has_next marks the end. An empty page doesn't, because page=0 is empty
        # but still says has_next=true.
        if not _field(data, "has_next", bool):
            return quotes
    raise DetectiveError(f"Stopped after {max_pages} pages without reaching the end")


def _parse_quote(item: object) -> Quote:
    return Quote(
        text=_field(item, "text", str),
        author=_field(_field(item, "author", dict), "name", str),
        tags=tuple(_field(item, "tags", list)),
    )


def _field(data: object, name: str, expected: type):
    """Returns a field, or names it in the error if it's missing or has the wrong type."""
    if not isinstance(data, dict) or not isinstance(data.get(name), expected):
        raise DetectiveError(f"The scroll response has a missing or invalid field: '{name}'")
    return data[name]
