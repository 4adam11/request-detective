"""Command-line tool: python -m request_detective {scroll,filter}"""

import argparse
import json
import sys
from collections.abc import Callable
from dataclasses import asdict

from .client import PoliteClient
from .models import DetectiveError, Quote
from .scroll import fetch_scroll
from .viewstate import filter_quotes

COMMANDS: dict[str, Callable[[PoliteClient, argparse.Namespace], list[Quote]]] = {
    "scroll": lambda client, args: fetch_scroll(client),
    "filter": lambda client, args: filter_quotes(client, args.author, args.tag),
}


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="request_detective",
        description="Recreates request flows from quotes.toscrape.com, a scraping practice site.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("scroll", help="case 1: get every quote from the infinite scroll page")
    search = commands.add_parser("filter", help="case 3: search using the ViewState form")
    search.add_argument("--author", required=True, help='for example "Albert Einstein"')
    search.add_argument("--tag", required=True, help="one of that author's tags, for example change")
    return parser


def main(argv: list[str] | None = None, client: PoliteClient | None = None) -> int:
    # Some Windows terminals use cp1252, which can't display every character.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")

    args = _parser().parse_args(argv)
    own_client = client is None
    client = client or PoliteClient()
    try:
        quotes = COMMANDS[args.command](client, args)
    except DetectiveError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    finally:
        if own_client:
            client.close()

    output = {"count": len(quotes), "quotes": [asdict(quote) for quote in quotes]}
    print(json.dumps(output, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
