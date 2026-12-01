"""Case 3: the filter form that uses ViewState. See case 3 in FINDINGS.md.

This follows the same three steps as the browser and only sends state values the site provided. The
experiments show that shorter and edited values can work too, but the client doesn't rely on that.
"""

import httpx
from bs4 import BeautifulSoup, Tag

from .client import PoliteClient
from .models import DetectiveError, Quote

FORM_PATH = "/search.aspx"
FILTER_PATH = "/filter.aspx"
NOTHING_SELECTED = "----------"


def filter_quotes(client: PoliteClient, author: str, tag: str) -> list[Quote]:
    # Step 1: load the form to get the author list and the first state value.
    form = _parse(client.request("GET", FORM_PATH))
    _check_option(form, "author", author)

    # Step 2: choosing an author submits the form without the Search button. The response has that
    # author's tags and a new state value.
    form = _post(client, {"author": author, "tag": NOTHING_SELECTED, "__VIEWSTATE": _state(form)})
    _check_option(form, "tag", tag)

    # Step 3: search using the state value from step 2.
    form = _post(
        client,
        {"author": author, "tag": tag, "submit_button": "Search", "__VIEWSTATE": _state(form)},
    )
    quotes = [_parse_quote(element) for element in form.select(".quote")]
    if not quotes:
        raise DetectiveError("The search returned no quotes, even though the site listed this tag")
    return quotes


def _parse(response: httpx.Response) -> BeautifulSoup:
    return BeautifulSoup(response.text, "html.parser")


def _post(client: PoliteClient, fields: dict[str, str]) -> BeautifulSoup:
    response = client.request("POST", FILTER_PATH, data=fields)
    # The site redirects to the empty form when it rejects a state value (experiments 6, 8, 11 and 13).
    if response.url.path != FILTER_PATH:
        raise DetectiveError("The site rejected the state value and went back to the empty form")
    return _parse(response)


def _state(form: BeautifulSoup) -> str:
    element = form.find("input", attrs={"name": "__VIEWSTATE"})
    value = element.get("value") if isinstance(element, Tag) else None
    if not value:
        raise DetectiveError("The form is missing its __VIEWSTATE value")
    return str(value)


def _check_option(form: BeautifulSoup, name: str, wanted: str) -> None:
    select = form.find("select", attrs={"name": name})
    if not isinstance(select, Tag):
        raise DetectiveError(f"The form is missing its {name} list")
    values = {str(o.get("value") or o.get_text(strip=True)) for o in select.find_all("option")}
    if wanted not in values - {NOTHING_SELECTED}:
        raise DetectiveError(f"The site doesn't list the {name} '{wanted}'")


def _parse_quote(element: Tag) -> Quote:
    def text(name: str) -> str:
        part = element.select_one(f".{name}")
        if part is None:
            raise DetectiveError(f"A search result is missing its '{name}'")
        return part.get_text(strip=True)

    return Quote(text=text("content"), author=text("author"), tags=(text("tag"),))
