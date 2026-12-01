# Findings

**Who did this:** Claude, an AI assistant, carried out these investigations at the repo owner's
request on 30 November 2026. The owner's own checks go in [Owner's checks](#owners-checks).

**How:** Claude captured the normal flow in a Chromium-based browser pane, then replayed it in Python
with `httpx`. Most experiments changed one thing at a time. Automated requests were sent at least one
second apart, without cookies. The experiments were one-off scripts that aren't in this repo.

**Not a blind test:** this is a well-known practice site, and Claude may have seen descriptions of it
in its training data. No first guesses were recorded. The results below are all from live requests.

State values aren't included. Only their structure, length and whether they changed are described.

---

## Case 1: infinite scroll (`/scroll`)

### What was captured

| Question | Answer |
|---|---|
| What triggers the request? | The page loading, then scrolling to the bottom |
| Method and path | `GET /api/quotes` |
| Parameters | `page`, starting at 1 and going up by 1 |
| Response | JSON with `quotes`, `has_next`, `page`, `tag` and `top_ten_tags` |
| Each quote | `text`, `tags`, and `author` with `name`, `slug` and `goodreads_link` |

The browser requested `page=1` on load and `page=2` after one scroll. The page's own script sends
these requests and only asks for more while `has_next` is true.

### Experiments

| # | Change | Result | What it shows |
|---|---|---|---|
| 1 | Replayed `page=1` without cookies | 200, 10 quotes, no cookie set | No session is needed |
| 2 | Removed `User-Agent` | Same status, fields and number of quotes | That header isn't needed |
| 3 | Removed `page` | 200, `page: 1`, 10 quotes | `page` defaults to 1 |
| 4 | Used `page=0`, `-1` and `abc` | 0: 200, no quotes, **`has_next: true`**. -1: 200, 10 quotes. abc: 500 | Page numbers aren't fully checked, and an empty page doesn't reliably mean the end |
| 5 | Added `tag=love`, which the page didn't send | 200, `tag: "love"`, 10 quotes | The API reads `tag`. Whether the quotes were filtered wasn't checked |
| 6 | Requested pages from 1 until `has_next` was false | 10 pages of 10 quotes. `has_next` was false on page 10 | `has_next` marks the end |
| 7 | Requested `page=11` | 200, no quotes, `has_next: false` | Going past the end doesn't cause an error |

**Smallest request tested that works:** `GET /api/quotes`, which returns page 1. Add `page=N` for the
other pages. Headers other than `User-Agent` weren't removed one by one.

**Live check:** `python -m request_detective scroll` returned 100 quotes, all different.

**Still unknown:** why `page=-1` returns quotes, and whether `tag` filters them. The quotes had 50
different author names but the case 3 form lists 49, and the reason for this wasn't investigated.

```mermaid
sequenceDiagram
    participant C as Client
    participant S as Server
    loop until has_next is false
        C->>S: GET /api/quotes?page=N
        S-->>C: JSON with quotes and has_next
    end
```

---

## Case 2: login

**Not investigated.** Claude doesn't submit logins on outside sites, even with made-up details, so this
case was dropped, as the original plan allowed.

---

## Case 3: ViewState filter form (`/search.aspx`)

### What was captured

The browser showed one GET followed by two POSTs. The form fields come from the page's HTML and script
and were confirmed by replaying the requests. The browser tool didn't show the POST bodies.

| # | Action | Request | Fields | Result |
|---|---|---|---|---|
| 1 | Open the form | `GET /search.aspx` | None | Author list and state 0 |
| 2 | Choose an author | `POST /filter.aspx` | `author`, `tag` (placeholder), `__VIEWSTATE` (state 0) | That author's tags and state 1 |
| 3 | Choose a tag and click Search | `POST /filter.aspx` | `author`, `tag`, `submit_button`, `__VIEWSTATE` (state 1) | Matching quotes and state 2 |

No response set a cookie, and each experiment request used a new client.

### Experiments

Unless noted, these searched for Albert Einstein and the tag `change`. The normal result is 1 quote.

| # | Change | Result | What it shows |
|---|---|---|---|
| 1 | Loaded the form twice | The state was different each time | The state isn't fixed |
| 2 | Followed the normal flow | 1 quote. Each response returned a new state | This is the result to compare with |
| 3 | Searched with state 0 | 1 quote | Search doesn't need the latest state |
| 4 | Removed `__VIEWSTATE`, in step 2 and then in step 3 | 500 both times | The field must be sent |
| 5 | Replaced the last 6 characters of state 1 | 1 quote | That change wasn't detected |
| 6 | Sent an empty state | 302 | An empty state is rejected |
| 7 | Sent `hello`, which isn't valid base64 | 500 | It causes a server error |
| 8 | Sent base64 for `hello world` | 302 | Valid base64 isn't enough |
| 9 | Sent the first half of state 1 | 1 quote | The whole value isn't needed |
| 10 | Decoded the states | See below | The values can be read and aren't encrypted |
| 11 | Removed only Einstein from state 0's list | 302 to `/search.aspx` | **His name has to be there** |
| 12 | Sent a list with only Einstein, with and without the ID | 1 quote each time | **His name is enough** |
| 13 | Sent a list with only the ID | 302 to `/search.aspx` | The ID alone isn't enough |
| 14 | Changed the ID in state 0, then removed it | 1 quote each time | The ID wasn't checked in these tests |
| 15 | Searched for a made-up author who was in the list | 200, no quotes | The server relies on the submitted list here, not just its own authors |
| 16 | Left out `submit_button` | 1 quote | The button field isn't needed |
| 17 | Sent the same search again with state 1 | Same result and returned state | The state wasn't single-use in this test |
| 18 | Searched for Jane Austen with Einstein's state 1, keeping the tag `change`. Then searched for Einstein with Jane Austen's state | Jane Austen: 200, no quotes. Einstein: 1 quote | The state isn't limited to the author chosen earlier |

**What the state contains:** base64 text that decodes to values separated by commas. State 0 had a
32-character hexadecimal ID followed by all 49 author names. Each step added the submitted tag value
to the end: first the placeholder, then `change`.

### Conclusion

`__VIEWSTATE` is required. In these tests, the server checked that the **submitted author was in the
submitted state's list**. It didn't check that the state was the latest one, that the ID was
unchanged, or that the value was intact. Experiment 3 also worked when the tag wasn't in the list.
There was no sign of a signature being checked.

This fits a simplified imitation of ASP.NET ViewState made for practice. **It says nothing about how
real ASP.NET sites behave**, because they normally use a signature to detect changes to ViewState.

The client still follows the normal three steps. It needs step 2 to get the author's tags, and it only
sends state values the site provided.

### Wrong turns

- **It looked as if each step needed the latest state**, because every response returned a new one.
  Experiment 3 ruled that out.
- **Experiment 5 didn't prove that any change would be accepted**, because it only changed the end of
  the value. Experiments 11–14 changed specific parts of the list to find what mattered.
- **Quote marks looked garbled in early output.** The site was sending valid UTF-8. The test script
  used `python -I`, which ignored the `PYTHONIOENCODING` setting, so Windows used another encoding.
  The command-line tool switches its output to UTF-8.

**Live check:** the browser and `python -m request_detective filter --author "Albert Einstein" --tag
change` returned the same quote, author and tag.

**Still unknown:** what the ID is for, how the server compares names, and whether other authors and
tags behave the same way. The server's code isn't visible, so the conclusion is based only on these
tests.

```mermaid
sequenceDiagram
    participant C as Client
    participant S as Server
    C->>S: GET /search.aspx
    S-->>C: Author list and state 0
    C->>S: POST /filter.aspx (author, empty tag, state 0)
    S-->>C: That author's tags and state 1
    C->>S: POST /filter.aspx (author, tag, Search, state 1)
    S-->>C: Matching quotes and state 2
```

---

## Owner's checks

**Not done yet.** The repo owner should only record what they ran themselves, including anything that
doesn't match the results above.

| Date and time | What I ran | What I expected | What happened | Same as above? |
|---|---|---|---|---|
| | | | | |
| | | | | |
| | | | | |

**How it works, in my own words:**
