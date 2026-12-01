from urllib.parse import parse_qs

import httpx
import pytest

from request_detective.client import PoliteClient
from request_detective.models import DetectiveError, Quote
from request_detective.viewstate import filter_quotes

EMPTY = "----------"


def form(state, authors=("Jane Austen", "Mark Twain"), tags=(), results=""):
    def options(values):
        return "".join(f'<option value="{v}">{v}</option>' for v in values)

    state_input = f'<input type="hidden" name="__VIEWSTATE" value="{state}">' if state else ""
    return (
        f'<form action="/filter.aspx"><select name="author"><option>{EMPTY}</option>{options(authors)}</select>'
        f'<select name="tag"><option>{EMPTY}</option>{options(tags)}</select>{state_input}</form>{results}'
    )


RESULT = (
    '<div class="quote"><span class="content">“A quote”</span> - '
    '<span class="author">Jane Austen</span> (<span class="tag">books</span>)</div>'
)


def make_client(*pages):
    """Returns the pages in order and records each request's method, path and form fields."""
    sent = []
    remaining = list(pages)

    def handler(request):
        fields = {k: v[0] for k, v in parse_qs(request.content.decode(), keep_blank_values=True).items()}
        sent.append((request.method, request.url.path, fields))
        page = remaining.pop(0)
        return page if isinstance(page, httpx.Response) else httpx.Response(200, html=page)

    return PoliteClient(transport=httpx.MockTransport(handler), sleep=lambda s: None), sent


def test_replays_recorded_sequence_with_the_state_from_each_previous_step():
    client, sent = make_client(
        form("STATE-0"),
        form("STATE-1", tags=("books",)),
        form("STATE-2", tags=("books",), results=RESULT),
    )

    result = filter_quotes(client, "Jane Austen", "books")

    assert result == [Quote("“A quote”", "Jane Austen", ("books",))]
    assert sent == [
        ("GET", "/search.aspx", {}),
        ("POST", "/filter.aspx", {"author": "Jane Austen", "tag": EMPTY, "__VIEWSTATE": "STATE-0"}),
        (
            "POST",
            "/filter.aspx",
            {"author": "Jane Austen", "tag": "books", "submit_button": "Search", "__VIEWSTATE": "STATE-1"},
        ),
    ]


@pytest.mark.parametrize("author", ["Nobody Real", EMPTY])
def test_unknown_author_is_named(author):
    client, sent = make_client(form("STATE-0"))

    with pytest.raises(DetectiveError, match=f"author '{author}'"):
        filter_quotes(client, author, "books")

    assert len(sent) == 1


def test_unknown_tag_is_named():
    client, sent = make_client(form("STATE-0"), form("STATE-1", tags=("books",)))

    with pytest.raises(DetectiveError, match="tag 'space'"):
        filter_quotes(client, "Jane Austen", "space")

    assert len(sent) == 2


def test_missing_first_state_is_reported():
    client, sent = make_client(form(None))

    with pytest.raises(DetectiveError, match="__VIEWSTATE"):
        filter_quotes(client, "Jane Austen", "books")

    assert len(sent) == 1


def test_missing_second_state_is_reported():
    client, sent = make_client(form("STATE-0"), form(None, tags=("books",)))

    with pytest.raises(DetectiveError, match="__VIEWSTATE"):
        filter_quotes(client, "Jane Austen", "books")

    assert len(sent) == 2


def test_missing_list_is_named():
    client, _ = make_client('<input type="hidden" name="__VIEWSTATE" value="STATE-0">')

    with pytest.raises(DetectiveError, match="author list"):
        filter_quotes(client, "Jane Austen", "books")


def test_rejected_state_is_reported():
    # A rejected state gets a redirect back to the empty form, which must not look like "no results".
    client, _ = make_client(
        form("STATE-0"),
        httpx.Response(302, headers={"location": "/search.aspx"}),
        form("STATE-NEW"),
    )

    with pytest.raises(DetectiveError, match="rejected"):
        filter_quotes(client, "Jane Austen", "books")


def test_listed_tag_without_results_is_reported():
    client, _ = make_client(
        form("STATE-0"), form("STATE-1", tags=("books",)), form("STATE-2", tags=("books",))
    )

    with pytest.raises(DetectiveError, match="no quotes"):
        filter_quotes(client, "Jane Austen", "books")


def test_incomplete_quote_names_the_missing_part():
    broken = '<div class="quote"><span class="content">“A quote”</span></div>'
    client, _ = make_client(
        form("STATE-0"), form("STATE-1", tags=("books",)), form("STATE-2", tags=("books",), results=broken)
    )

    with pytest.raises(DetectiveError, match="'author'"):
        filter_quotes(client, "Jane Austen", "books")
