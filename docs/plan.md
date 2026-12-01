# Request Detective Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan
> task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking. **Don't investigate the site
> yourself.** Each case must be built from the author's `FINDINGS.md`.

> **What changed (30 November):** the repo owner ("the author" below) asked the AI assistant to do
> the investigation itself. This replaces the rule against investigating the site, the findings gate,
> and the steps where the author runs the live checks. Task 4 (login) was dropped. Tasks 1–3 and 5 are
> done, but their checkboxes were left unticked. The tests for all the modules were written together
> and failed because the package didn't exist yet. The code was then written and the tests passed.
> It was published on 1 December before the owner had recorded any checks of their own. The rest of this file is the original plan.

**Goal:** Recreate three request flows the author has reverse-engineered, with evidence and offline tests.

**Architecture:** One client enforces the safety rules for every request. Each case is a module that
uses the client, and a small command-line tool runs the cases and prints JSON.

**Tech Stack:** Python 3.10+, `httpx`, `beautifulsoup4`, `pytest`

**Spec:** `docs/design.md`

## Global Constraints

- Only send requests to `https://quotes.toscrape.com`, including when following redirects.
- Wait at least one second between requests, and use a 10-second timeout.
- Tests use `httpx.MockTransport` and made-up responses, and never contact the site.
- **Findings gate:** don't start a case's code or tests until the author has filled in its section of
  `FINDINGS.md`. If something is missing, ask the author to test it. Don't fill it in for them.
- Never save or print passwords, cookies or tokens. The login command makes up its own details and
  doesn't accept any from the user.
- Commit only when the author says so. Nothing is pushed until Task 6.

## Review Focus

1. The site is down, slow or returns an error: show a one-line message and exit with code 1 (Task 2).
2. A redirect goes to another site: block it before the request is sent (Task 2).
3. A response is missing something the findings say is needed: name what's missing instead of
   reporting success with no results (Tasks 3–5).
4. Paging never ends: stop at `max_pages` and raise an error (Task 3).
5. The Windows terminal can't display a character: print the results without crashing (Task 2).

## Files

| File | Purpose |
|---|---|
| `FINDINGS.md` | The author's evidence, which all case code is based on |
| `request_detective/client.py` | Safety rules for every request |
| `request_detective/models.py` | `Quote` and the shared error type |
| `request_detective/scroll.py`, `login.py`, `viewstate.py` | One module per case |
| `request_detective/__main__.py` | Command-line tool |
| `tests/test_*.py` | Offline tests, one file per module |

---

### Task 1: Project setup

**Files:** Create `.gitignore`, `requirements.txt`, `README.md`, `FINDINGS.md`

- [ ] **Step 1:** Create the files. `FINDINGS.md` has blank sections and contains no answers.
- [ ] **Step 2:** Run `git init -b main`, then
  `git check-ignore test.har captures/a.txt .env notes.local.md cookies.txt`.
  Expected: all five paths are printed.

### Task 2: Shared client and command-line tool

**Files:** Create `pyproject.toml` (pytest setting `pythonpath = ["."]`),
`request_detective/{__init__,models,client,__main__}.py`, `tests/test_client.py`, `tests/test_cli.py`

**Interfaces (produces):**
- `Quote(text: str, author: str, tags: tuple[str, ...])`, a frozen dataclass
- `DetectiveError(Exception)`, with a message that is safe to show the user
- `PoliteClient(transport: httpx.BaseTransport | None = None, min_interval: float = 1.0, sleep=time.sleep, clock=time.monotonic)`
- `PoliteClient.request(method: str, path: str, **kwargs) -> httpx.Response`, which keeps cookies in
  memory, follows redirects and turns `httpx.HTTPError` and 4xx/5xx responses into `DetectiveError`
- `main(argv: list[str] | None = None, client: PoliteClient | None = None) -> int`, with a
  `COMMANDS: dict[str, Callable[[PoliteClient, argparse.Namespace], object]]` that cases add to

Use an `httpx` request hook for the site check and delay, so they also apply to every redirect.

- [ ] **Step 1:** With the author's OK, create `.venv` and install `requirements.txt` from PyPI.
- [ ] **Step 2:** Write failing tests:
  - `test_waits_between_requests`: with a fake clock that doesn't advance, the second request calls `sleep(1.0)`.
  - `test_blocks_other_hosts` and `test_blocks_plain_http`: each raises `DetectiveError`, and the transport gets 0 requests.
  - `test_blocks_redirect_to_other_host`: raises `DetectiveError`, and the transport gets only the first request.
  - `test_timeout_and_500_become_detective_error`: both raise `DetectiveError`.
  - `test_cli_error_is_one_line`: a command that raises `DetectiveError("site down")` returns 1, and stderr is `Error: site down\n`.
  - `test_cli_prints_unicode_on_cp1252`: with a cp1252 stdout, a result containing `“日本”` returns 0.
- [ ] **Step 3:** Run `.venv\Scripts\python -m pytest -v`. Expected: the tests fail because the modules don't exist.
- [ ] **Step 4:** Write the code using the interfaces above. Switch stdout to UTF-8 before printing.
- [ ] **Step 5:** Run the tests again. Expected: all pass. Then ask the author whether to commit.

### Task 3: Case 1, infinite scroll

**Gate:** Case 1 in `FINDINGS.md` is complete.
**Files:** Create `request_detective/scroll.py`, `tests/test_scroll.py`; modify `request_detective/__main__.py`
**Interfaces:** Consumes Task 2. Produces `fetch_scroll(client: PoliteClient, max_pages: int = 50) -> list[Quote]` and the `scroll` command.

- [ ] **Step 1:** Make two small fake pages that match the recorded response, then write failing tests:
  - `test_collects_pages_in_order`: returns both pages' quotes in order, and the requests match the recorded method, path and parameters.
  - `test_stops_at_recorded_end_signal`: exactly two requests are sent.
  - `test_page_limit_raises`: if the end never comes, `max_pages=2` sends two requests and raises `DetectiveError`.
  - `test_missing_field_is_named`: the error includes the missing field's name.
- [ ] **Step 2:** Run `pytest tests/test_scroll.py -v`. Expected: the tests fail because the function doesn't exist.
- [ ] **Step 3:** Write `fetch_scroll` and add the command, with a comment linking each protocol choice to its finding.
- [ ] **Step 4:** Run all the tests. Expected: all pass. The author then runs `python -m request_detective scroll` on the live site and records the number of quotes.

### Task 4: Case 2, login (skip if behind at 11 am)

**Gate:** Case 2 in `FINDINGS.md` is complete.
**Files:** Create `request_detective/login.py`, `tests/test_login.py`; modify `request_detective/__main__.py`
**Interfaces:** Consumes Task 2. Produces `attempt_login(client: PoliteClient) -> bool` and the `login` command, which prints only `{"logged_in": true}` or `{"logged_in": false}`.

- [ ] **Step 1:** Write failing tests from the findings:
  - `test_login_replays_recorded_sequence`: requests, fields and session state match the findings, and the result is `True`.
  - `test_missing_success_signal_returns_false`: returns `False`.
  - `test_missing_token_is_reported`: raises `DetectiveError`, and no login request is sent.
  - `test_output_has_no_secrets`: the output doesn't contain the fake token, cookie, username or password.
- [ ] **Step 2:** Run `pytest tests/test_login.py -v`. Expected: the tests fail because the function doesn't exist.
- [ ] **Step 3:** Write `attempt_login` and add the command. Use `secrets.token_hex(8)` to make up the username and password.
- [ ] **Step 4:** Run all the tests. Expected: all pass. The author then runs the live login and records the result.

### Task 5: Case 3, ViewState filter

**Gate:** Case 3 in `FINDINGS.md` is complete.
**Files:** Create `request_detective/viewstate.py`, `tests/test_viewstate.py`; modify `request_detective/__main__.py`
**Interfaces:** Consumes Task 2. Produces `filter_quotes(client: PoliteClient, author: str, tag: str) -> list[Quote]` and the `filter --author NAME --tag NAME` command.

- [ ] **Step 1:** Write failing tests from the findings:
  - `test_replays_recorded_sequence`: every request's path and fields match the findings, in order.
  - `test_uses_state_from_the_recorded_step`: each fake response has a different state value, and each request sends the one the findings call for.
  - `test_unknown_author_or_tag_is_named`: the error includes the value that isn't available.
  - `test_missing_state_is_reported`: raises `DetectiveError`, and no further requests are sent.
- [ ] **Step 2:** Run `pytest tests/test_viewstate.py -v`. Expected: the tests fail because the function doesn't exist.
- [ ] **Step 3:** Write `filter_quotes` and add the command, with comments linking to the findings.
- [ ] **Step 4:** Run all the tests. Expected: all pass. The author then compares one live result with what the browser shows.

### Task 6: Write-up, checks and publishing

**Files:** Modify `README.md`, `FINDINGS.md`

- [ ] **Step 1:** Update the README with working commands, limits, the practice-site statement and exactly what AI helped with. Remove anything about skipped cases.
- [ ] **Step 2:** The author explains each flow without notes. Fix anything they can't explain.
- [ ] **Step 3:** Run all the tests. Expected: all pass.
- [ ] **Step 4:** Review every file from `git ls-files --cached --others --exclude-standard` for real
  passwords, cookies, tokens, HAR data and personal details. Expected: none.
- [ ] **Step 5:** Before the first commit, the author chooses the name and email shown on commits. A
  GitHub `noreply` address keeps their email private. If there are already commits, check their
  author details before pushing.
- [ ] **Step 6:** The author creates an empty GitHub repo and confirms its name, visibility and what
  will be pushed. Only then commit and push.
- [ ] **Step 7:** Write the 3–4 line note using only results recorded in `FINDINGS.md`.
