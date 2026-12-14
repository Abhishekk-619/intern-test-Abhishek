# Code review: enrolment lookup + notify

Thanks for putting this up. The intent is clear and the functions are small, which makes them easy to review. Below are my comments, most important first. The first two need fixing before merge. The rest are suggestions I'd be happy to pair on. Line numbers refer to the PR.

## Must fix before merge

**1. SQL injection (lines 8 and 19).** The learner and course ids are pasted into the SQL string. Any caller who can control `d["learner"]` can change the query: `' OR '1'='1` returns every learner's enrolments, and worse payloads are possible. This is personal data about other people's employees, so it's also a privacy breach. Fix: use placeholders and let sqlite escape the value: `cur.execute("... WHERE learner_id = ?", (learner_id,))`.

**2. A live API key in the source (line 3).** The `kt_live_` prefix suggests a production key. Anyone with repository access can send email as us, and once a key is in git history, deleting the line doesn't remove it. Fix: read it from an environment variable (`os.environ["MAIL_API_KEY"]`), add `.env` to `.gitignore`, and **rotate this key now**, since it should be treated as leaked even after the fix.

## Should fix

**3. Failures in `notify` disappear (lines 28–33).** The bare `except: pass` swallows everything, including typos (`NameError`) and Ctrl-C. Also, `requests.post` doesn't raise on a 4xx/5xx response, so even without the `except` a rejected email would look like success. A learner who never gets their deadline reminder has no way to know, and neither do we. Suggest: add `timeout=10`, call `response.raise_for_status()`, catch `requests.RequestException` only, log it, and return `True`/`False` so the caller can retry.

**4. Connections are never closed (lines 6 and 17).** Each call opens a new SQLite connection and leaves it to the garbage collector. Under load this leaks file handles and can leave the database locked. One trap I nearly fell into: `with sqlite3.connect(...) as conn:` does **not** close the connection. In sqlite3 that block only commits or rolls back. Use `contextlib.closing(sqlite3.connect(...))`, or open one connection per request and close it in `finally`.

**5. No timeout on the HTTP call (line 29).** Without `timeout=`, a slow mail provider can hang the calling request or worker forever. (Same fix as point 3.)

## Nice to have

**6. Filter in SQL, not Python (lines 8–13, 19–24).** `SELECT *` fetches every enrolment, including inactive ones, then discards most of them in the loop. `SELECT course_id, status FROM enrolments WHERE learner_id = ? AND status = 'active'` is faster and the intent is clearer.

**7. Column positions instead of names (lines 12–13, 23–24).** `r[2]` and `r[3]` silently break if a column is added or reordered. `conn.row_factory = sqlite3.Row` lets you write `row["status"]`. Selecting named columns (point 6) fixes this too.

**8. `get` and `get2` are the same function twice (lines 5–25).** One helper such as `_active_enrolments(column, value)` behind two clearly named functions removes the copy-paste. Allow-list `column` so it can't become a new injection point.

**9. Names and inputs (lines 5, 16, 27).** `get_active_courses_for_learner(learner_id: str)` says what `get(d)` does. Taking the id directly instead of a dict also means a missing key fails clearly at the call site, not as a `KeyError` deep inside.

**10. Who is `to` (line 31)?** `notify(learner, ...)` passes `learner` as the email recipient. If that's a learner id rather than an email address, every message fails, and point 3 hides it. Worth a quick check, and a test.

**11. Tests.** A test with a learner id containing a quote (`O'Brien`) would have caught point 1, and a mocked failing mail API would have caught point 3. Happy to help set those up.
