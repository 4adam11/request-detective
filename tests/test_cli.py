import io
import json
import sys

import pytest

from request_detective import __main__ as cli
from request_detective.models import DetectiveError, Quote


def test_cli_error_is_one_line(monkeypatch, capsys):
    def fail(client, args):
        raise DetectiveError("site down")

    monkeypatch.setitem(cli.COMMANDS, "scroll", fail)

    assert cli.main(["scroll"], client=object()) == 1
    captured = capsys.readouterr()
    assert captured.err == "Error: site down\n"
    assert captured.out == ""


def test_cli_prints_unicode_on_cp1252(monkeypatch):
    buffer = io.BytesIO()
    monkeypatch.setattr(sys, "stdout", io.TextIOWrapper(buffer, encoding="cp1252"))
    monkeypatch.setitem(cli.COMMANDS, "scroll", lambda client, args: [Quote("“日本”", "A", ("t",))])

    assert cli.main(["scroll"], client=object()) == 0

    sys.stdout.flush()
    output = json.loads(buffer.getvalue().decode("utf-8"))
    assert output == {"count": 1, "quotes": [{"text": "“日本”", "author": "A", "tags": ["t"]}]}


def test_filter_passes_author_and_tag(monkeypatch, capsys):
    seen = []
    monkeypatch.setitem(cli.COMMANDS, "filter", lambda client, args: seen.append((args.author, args.tag)) or [])

    assert cli.main(["filter", "--author", "Jane Austen", "--tag", "books"], client=object()) == 0

    assert seen == [("Jane Austen", "books")]
    assert json.loads(capsys.readouterr().out) == {"count": 0, "quotes": []}


def test_filter_needs_author_and_tag():
    with pytest.raises(SystemExit):
        cli.main(["filter"], client=object())
