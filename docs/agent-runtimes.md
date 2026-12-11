# Agent runtimes

Stages that need an agent run it through an adapter in
`src/matterlens/agent_runtime`, selected with `--runtime`. Every adapter takes
the same request (prompt, working directory, model, MCP servers, wall-clock
budget) and writes the same run record, so results are comparable across
harnesses and models.

| Runtime | Status |
| --- | --- |
| `opencode` | Implemented (tested with OpenCode 1.19.5) |
| `claude` | Implemented (tested with Claude Code 2.1.330) |
| `codex` | Not implemented |

## Trying a harness and model

`matterlens agent` runs a single prompt:

```console
matterlens agent --runtime opencode --model <provider/model> \
  --prompt-file prompt.md --workdir work --output runs/example --timeout 600 \
  [--tools jadx,mobile-mcp | --tools all]
```

## Models outside the harness

Models that are not built into the harness (a LiteLLM proxy, a self-hosted
endpoint) are declared in a JSON file holding a fragment of the harness's own
configuration, passed with `--runtime-config`. For OpenCode this is a
`provider` block; reference keys as `{env:NAME}` so they are never written to
the run record. Keep such files out of the repository (`*.local.json` in an
ignored directory).

## Isolation from your own setup

- **OpenCode** keeps each run's state inside the run directory and ignores
  user-level instructions and skills, so provider credentials must come from
  environment variables.
- **Claude Code** runs share one MatterLens-only configuration directory,
  `.tools/claude-home`, with none of your settings, CLAUDE.md, memory, skills,
  plugins, hooks or MCP servers; their sessions are stored there and copied
  into each run record. Log in to it once, with a subscription or an API key:
  `matterlens login claude` (then `/login` and `/exit`); `--status` checks
  it. Runs on a subscription share its usage limits with your own Claude use.

## The run record

Each agent run (and each profiling session) writes:

- `prompt.md`: the prompt as sent;
- `events.jsonl`: harness-neutral events (`text`, `reasoning`, `tool_call`,
  `step`, `error`);
- `result.json`: status, harness and version, model, duration, step and
  tool-call counts, token usage and cost;
- `harness/`: the raw event stream, stderr, generated config and exported
  session of the harness.

## Harness versions

Harness recipes are in `src/matterlens/agent_runtime/harnesses/` and are
installed by `matterlens setup`. An executable is looked up in this order:
its environment override (e.g. `MATTERLENS_OPENCODE_BIN`), `.tools/`, then
`PATH`. A run refuses to start if the harness is not the pinned version; set
`MATTERLENS_ALLOW_UNPINNED_HARNESS=1` to run anyway with a warning.
