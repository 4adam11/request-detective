# Request Detective: design

Approved 30 November 2026. Deadline: 1 December 2026, 4:00 pm.

## What changed

Later on 30 November, the repo owner ("the author" below) asked the AI assistant to do the
investigation and build itself. This replaces the parts of the original design that conflict with it:

- **The AI assistant did the investigation.** The original design called this a failure because the
  author planned to present the investigation as their own. It can't be presented that way now, so the
  README, `FINDINGS.md` and application note must say who did what.
- **Case 2 (login) was dropped**, because the assistant doesn't submit logins on outside sites.
- **The author can run their own checks** and record them under "Owner's checks" in `FINDINGS.md`.
  They should only claim what they've done.

The rest of this document is the original design, kept as a record.

## Why

An application asks for a 3–4 line note about a request or integration its author has
reverse-engineered. This project produces a real, small example that the author investigated and can
explain, with the evidence on GitHub.

## Goals

- Work out three request flows on quotes.toscrape.com, a public site made for scraping practice:
  1. infinite scroll (`/scroll`)
  2. login with a CSRF token (`/login`)
  3. a filter form that uses ViewState (`/search.aspx`)
- Recreate each flow in Python without a browser, with one command per case.
- Record the evidence, including failed attempts, in `FINDINGS.md`.
- Include offline tests, and a README covering usage, limits and what AI helped with.

## Non-goals

- Scraping commercial sites, or bypassing CAPTCHAs, bot detection or access controls.
- A general scraping framework, a user interface or a database.

## What would make this a failure

- The findings come from the AI or someone else's write-up instead of the author's own investigation.
- The author can't explain the code.
- The repo contains a real password, cookie, token or raw HAR file.
- The README or note hides that this is a practice site.

## Who does what

- **Author:** captures and replays requests in DevTools, changes one thing at a time, records the
  results, runs the live login with made-up details, and reviews the code.
- **AI assistant:** sets up the project, gives hints, and helps write the client and tests **from the
  author's recorded findings**. Code for a case starts only after its findings are filled in.

## Approaches considered

| Approach | Trade-off |
|---|---|
| **Practice site, three flows (chosen)** | Allowed and stable. It's well known, so the evidence and explanation have to stand out |
| A real company's site | More impressive, but its terms may forbid it and it could change or block requests |
| ReWear | Permission is clear, but having the source code makes it weak evidence |

## Technical choices (AI assistant's calls)

- Python 3.10+, with `httpx` for requests, `beautifulsoup4` for HTML and `pytest` for tests.
- Tests use `httpx.MockTransport` and small made-up responses, so they never contact the site.
- All requests go through one client that stays on the practice site, waits at least one second
  between requests, and has a timeout.
- HAR files, captures, `.env` files and local notes are ignored by Git.

## If time runs short

If the project is behind at 11 am on 1 December, drop case 2 and keep cases 1 and 3.

## Publishing

The author creates the GitHub repo. Its name and visibility are confirmed with them, and the files are
checked for private data, before anything is pushed.
