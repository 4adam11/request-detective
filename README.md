# Request Detective

This project works out how two website features talk to their server, then recreates those requests in
Python without a browser. It uses [quotes.toscrape.com](https://quotes.toscrape.com), a public site
**made for scraping practice**.

> **AI did most of this work.** Claude, an AI assistant, investigated the requests and wrote the code,
> tests and documents at the repo owner's request. See [Who did what](#who-did-what).

| Case | What was found |
|---|---|
| **Infinite scroll** (`/scroll`) | The quotes come from `GET /api/quotes?page=N`, and `has_next` marks the end. An empty page doesn't reliably mean the end: `page=0` is empty but still says there's more |
| **ViewState filter** (`/search.aspx`) | `__VIEWSTATE` is a readable base64 list. In these tests, the server checked that the chosen author was in the list, but didn't detect changes to the value |

A third case, login, was dropped. [FINDINGS.md](FINDINGS.md) has the experiments, wrong turns and open
questions. The ViewState result is only about this practice site, not real ASP.NET sites.

## Run it

You need Python 3.10 or newer. It has only been tested on Windows with Python 3.14. In PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m request_detective scroll
.venv\Scripts\python -m request_detective filter --author "Albert Einstein" --tag change
```

On macOS or Linux, use `.venv/bin/python` instead of `.venv\Scripts\python`. Results are printed as
JSON. If something goes wrong, you'll see a one-line error and the exit code will be 1.

Run the tests, which don't use the network:

```powershell
.venv\Scripts\python -m pytest
```

## How the code works

| File | Purpose |
|---|---|
| `request_detective/client.py` | Sends every request. It only allows HTTPS requests to the practice site, waits at least one second between them and uses a 10-second timeout. The site check and delay also apply to redirects |
| `request_detective/scroll.py` | Gets each page until `has_next` is false, up to 50 pages |
| `request_detective/viewstate.py` | Follows the form's three steps, using the state value from each response in the next request |
| `request_detective/__main__.py` | Command-line tool |

If the site's responses change, the tool is designed to say what's missing instead of returning
incomplete results. A redirect back to the empty form is reported as a rejected state, not as "no
results".

## Limits

- It only works with this practice site and may stop working if the site changes.
- The tests use small made-up responses, so they can't tell if the live site has changed.
- The findings are based on a small set of tests, and the server's code isn't visible.
- The one-off scripts used for the experiments aren't included.

## Who did what

- **Claude (AI):** suggested the project and practice site, captured and tested the requests, and
  wrote the findings, code, tests and documents.
- **Repo owner:** chose this project, approved the plan, and asked Claude to do the investigation and
  build. Their own checks are recorded in
  [FINDINGS.md](FINDINGS.md#owners-checks). **None have been recorded yet.**

The [design](docs/design.md) and [build plan](docs/plan.md) explain how this changed during the project.
