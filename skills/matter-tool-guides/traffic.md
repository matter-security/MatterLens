# Traffic (HTTP Toolkit)

HTTP Toolkit intercepts both phones at once. The http-toolkit MCP tools read
what it captured.

## Use

- `events_list` with a `filter` in HTTP Toolkit's syntax, e.g.
  `hostname*=xiaomi method=POST`, `contains(matter)`, `contains(husky)`,
  `or(contains(noc), contains(cert))`, `status>=400`.
- `events_get-outline` for the headers, status and timing of one event;
  `events_get-request-body` / `events_get-response-body` for the bodies
  (`maxLength` and `offset` for large ones).
- `events_clear` empties the capture, for both phones. Save what you still
  need first.
- `intercept status|off|on <serial>` switches one phone's interception (it
  waits until the phone is intercepted or not, and online).

Most captured traffic is analytics and other noise. Filter on host and path
(`hostname*=<cloud host> not(path*=stat_info)`); `contains(...)` finds
nothing when bodies are encrypted.

**Full record.** MatterLens also records everything HTTP Toolkit captures
during a session, independently of you, in that session's
`sessions/NN-<phase>/traffic.har` (written when the session ends; earlier
sessions' files are complete). Look there for a request you did not save, e.g.
one captured before an `events_clear`. During the session the same record
grows in `sessions/NN-<phase>/traffic.jsonl` (one HAR entry per line, its
`_source` the client's User-Agent); it lags a few seconds behind, so wait about
10-20 s after an action before reading it. Reading it with a script is often
quicker than paging through `events_list`.

## Which phone sent it

Events carry no device field. Combine:

- **Account**: requests carry the signed-in account (user id in a cookie,
  header or body); owner and guest use different accounts. Learn each
  phone's id once (e.g. from a request made right after acting on one phone)
  and note both in the journal.
- **Device model**: the User-Agent or other headers often name the phone
  (your stage's testbed section says how each phone identifies itself).
- **Timing**, when it must be certain: `events_clear`, act on one phone only,
  then list.

## Evidence

For each request that matters, write one file under `evidence/` holding the
method, URL, status, the relevant headers, the request body and the response
body (decoded if the app encodes them), and name the phone and the role in
the file or the referring document.
