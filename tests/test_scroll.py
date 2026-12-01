import httpx
import pytest

from request_detective.client import PoliteClient
from request_detective.models import DetectiveError, Quote
from request_detective.scroll import fetch_scroll


def quote(text):
    return {"text": text, "author": {"name": "Author", "slug": "author"}, "tags": ["one", "two"]}


def make_client(pages):
    """Serves pages[n - 1] for ?page=n and records every request."""
    sent = []

    def handler(request):
        sent.append(request)
        return httpx.Response(200, json=pages[int(request.url.params["page"]) - 1])

    return PoliteClient(transport=httpx.MockTransport(handler), sleep=lambda s: None), sent


def test_collects_pages_in_order():
    client, sent = make_client(
        [
            {"quotes": [quote("first")], "has_next": True},
            {"quotes": [quote("second")], "has_next": False},
        ]
    )

    result = fetch_scroll(client)

    assert result == [Quote("first", "Author", ("one", "two")), Quote("second", "Author", ("one", "two"))]
    assert [(r.method, r.url.path, dict(r.url.params)) for r in sent] == [
        ("GET", "/api/quotes", {"page": "1"}),
        ("GET", "/api/quotes", {"page": "2"}),
    ]


def test_stops_at_recorded_end_signal():
    # The third page exists, so only has_next=False can be what stops the client.
    client, sent = make_client(
        [
            {"quotes": [quote("first")], "has_next": True},
            {"quotes": [quote("second")], "has_next": False},
            {"quotes": [quote("must not be fetched")], "has_next": False},
        ]
    )

    fetch_scroll(client)

    assert len(sent) == 2


def test_page_limit_raises():
    client, sent = make_client([{"quotes": [quote("x")], "has_next": True}] * 5)

    with pytest.raises(DetectiveError, match="2 pages"):
        fetch_scroll(client, max_pages=2)

    assert len(sent) == 2


@pytest.mark.parametrize(
    ("page", "missing"),
    [
        ({"quotes": []}, "has_next"),
        ({"has_next": False}, "quotes"),
        ({"quotes": [{"author": {"name": "A"}, "tags": []}], "has_next": False}, "text"),
        ({"quotes": [{"text": "x", "tags": []}], "has_next": False}, "author"),
        ({"quotes": [{"text": "x", "author": {}, "tags": []}], "has_next": False}, "name"),
        ({"quotes": [{"text": "x", "author": {"name": "A"}}], "has_next": False}, "tags"),
        ([], "quotes"),
    ],
)
def test_missing_field_is_named(page, missing):
    client, _ = make_client([page])

    with pytest.raises(DetectiveError, match=f"'{missing}'"):
        fetch_scroll(client)


def test_non_json_response_is_reported():
    transport = httpx.MockTransport(lambda r: httpx.Response(200, text="<html>"))

    with pytest.raises(DetectiveError, match="JSON"):
        fetch_scroll(PoliteClient(transport=transport, sleep=lambda s: None))
