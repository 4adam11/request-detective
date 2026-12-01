import httpx
import pytest

from request_detective.client import PoliteClient
from request_detective.models import DetectiveError


def make_client(handler, **kwargs):
    """A client that never touches the network, plus a list of the requests it sent."""
    sent = []

    def record(request):
        sent.append(request)
        return handler(request)

    kwargs.setdefault("sleep", lambda seconds: None)
    return PoliteClient(transport=httpx.MockTransport(record), **kwargs), sent


def test_waits_between_requests():
    waits = []
    client, sent = make_client(lambda r: httpx.Response(200), sleep=waits.append, clock=lambda: 0.0)

    client.request("GET", "/scroll")
    assert waits == []
    client.request("GET", "/scroll")

    assert waits == [1.0]
    assert len(sent) == 2


@pytest.mark.parametrize("url", ["https://example.com/", "http://quotes.toscrape.com/scroll"])
def test_blocks_other_hosts_and_plain_http(url):
    client, sent = make_client(lambda r: httpx.Response(200))

    with pytest.raises(DetectiveError, match="Blocked"):
        client.request("GET", url)

    assert sent == []


def test_blocks_redirect_to_other_host():
    client, sent = make_client(lambda r: httpx.Response(302, headers={"location": "https://example.com/"}))

    with pytest.raises(DetectiveError, match="Blocked"):
        client.request("GET", "/scroll")

    assert len(sent) == 1


def test_delay_also_applies_to_redirects():
    waits = []

    def handler(request):
        if request.url.path == "/start":
            return httpx.Response(302, headers={"location": "/end"})
        return httpx.Response(200)

    client, sent = make_client(handler, sleep=waits.append, clock=lambda: 0.0)

    response = client.request("GET", "/start")

    assert response.url.path == "/end"
    assert [r.url.path for r in sent] == ["/start", "/end"]
    assert waits == [1.0]


def test_timeout_becomes_detective_error():
    def handler(request):
        raise httpx.ReadTimeout("too slow", request=request)

    client, _ = make_client(handler)

    with pytest.raises(DetectiveError, match="Could not reach"):
        client.request("GET", "/scroll")


def test_500_becomes_detective_error():
    client, _ = make_client(lambda r: httpx.Response(500))

    with pytest.raises(DetectiveError, match="500"):
        client.request("GET", "/scroll")
