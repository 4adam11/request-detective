"""The only way this project sends requests, so its safety rules always apply."""

import time

import httpx

from .models import DetectiveError

HOST = "quotes.toscrape.com"
TIMEOUT_SECONDS = 10.0


class PoliteClient:
    """Stays on the practice site and leaves a gap between requests.

    Both rules run in an httpx request hook. httpx calls it before every request it sends, including
    each redirect, so a redirect can't skip them.
    """

    def __init__(
        self,
        transport: httpx.BaseTransport | None = None,
        min_interval: float = 1.0,
        sleep=time.sleep,
        clock=time.monotonic,
    ):
        self._min_interval = min_interval
        self._sleep = sleep
        self._clock = clock
        self._last_request: float | None = None
        self._http = httpx.Client(
            base_url=f"https://{HOST}",
            transport=transport,
            timeout=TIMEOUT_SECONDS,
            follow_redirects=True,
            event_hooks={"request": [self._before_request]},
        )

    def _before_request(self, request: httpx.Request) -> None:
        if request.url.scheme != "https" or request.url.host != HOST:
            raise DetectiveError(f"Blocked a request outside https://{HOST}")
        if self._last_request is not None:
            wait = self._min_interval - (self._clock() - self._last_request)
            if wait > 0:
                self._sleep(wait)
        self._last_request = self._clock()

    def request(self, method: str, path: str, **kwargs) -> httpx.Response:
        try:
            response = self._http.request(method, path, **kwargs)
        except httpx.HTTPError as error:
            raise DetectiveError(f"Could not reach {HOST} ({type(error).__name__})") from error
        if response.is_error:
            raise DetectiveError(f"{HOST} returned HTTP {response.status_code} for {response.url.path}")
        return response

    def close(self) -> None:
        self._http.close()
