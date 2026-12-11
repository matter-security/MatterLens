# When an agent needs a person

Agents can ask a person for help mid-session (tap a physical button, fix the
testbed, answer a question) by calling `ask_human`, a tool of MatterLens's
`human` MCP server. The answer comes back as the tool result and the agent
carries on.

## Answering

A request shows up on the terminal running the command, with a desktop
notification (`MATTERLENS_NOTIFY=0` turns these off). Answer it in any of
these ways; the first answer wins:

- type on that terminal (start with `!` when it cannot be done);
- from another shell:

  ```console
  matterlens requests                  # pending requests
  matterlens answer h20261123-204309 "Pressed the button on the hub"
  matterlens answer 204309 --cannot "The hub is offline"   # the id's end will do
  ```

- in the web UI (below).

Time spent waiting does not count against the session's time. If nobody
answers for a long time, the agent ends the session as `paused_for_human`;
running the command again continues it once the request is answered. A
request's id is the time it was asked (UTC). Requests and answers are kept in
the asking session's directory (`sessions/NN-<phase>/human/`).

## Web UI

```console
matterlens ui      # http://127.0.0.1:8766/
```

The page lists runs by vendor, each under the run it was built on (profile,
model, validation); a vendor's runs fold away under its name, and vendors are
ordered by their newest run or by name (the choice and the folds are kept in
the browser). It shows each session's live transcript (tool calls,
subagents, images), the documents and evidence the agent wrote, and the
pending requests, which can be answered there. A model run's Checking
Process tab shows the repair chain for review: each round's counterexample
trace step by step, its explanation, root cause and repair (with the diff),
and the PoC verdict once a validation run has tested it. It only reads run directories
and writes answers, so it can be started or restarted at any time, next to a
run started anywhere. Running it again reports the instance already running.
