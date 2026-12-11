# Modeling and checking

Model Construction and Checking turns a finished profile into a TLA+ model
of the vendor (modeling) and checks it against security properties
(checking). Its result is `model-checking-findings.md` / `.json`: one
counterexample trace per root cause, each explained, for PoC validation.

```console
matterlens setup tlaplus                     # TLA+ tools (needs Java)
matterlens model xiaomi --runtime claude --model claude-opus-5-5
matterlens check xiaomi --runtime claude --model claude-opus-5-5
matterlens check xiaomi --once               # the check matrix only, no agent
```

## `matterlens model`

An agent writes the model in a sequence of sessions driven by the
[`matter-modeling`](../skills/README.md) skill, on the library in
[`formal_model/`](../formal_model/README.md):

1. **fact-mapping**: from the profile, decide the entities, the facts to
   model, the assumptions and what is left out (`model-notes.md`);
2. **model-construction**: write `<Module>.tla` and `<Module>.cfg`, until the
   model parses, its structural invariants hold, every normal flow is
   reachable (the witnesses are violated) and a check finishes for each
   shared role.

It uses the latest finished profile of the vendor (`--profile <run>` picks
one). Sessions, resuming, `--note`, `--run` / `--new`, asking a person and the
web UI work as for profiling ([profiling.md](profiling.md)). The agent gets
`tlc-check`, the matter-spec MCP server and `rg`; no phone tools.

A model run lives in `workspace/<vendor>/models/<run>/`:

- `profile/`: the profile documents and evidence handed over (`summary.md`,
  `cloud-api.md`, `chip-sdk.md`, `app-data.md`, `scenarios/`, `boundary.md`,
  `testbed-initial.md`, `evidence/`; not the profiling journal);
- `vendor-notes.md`: a copy of `vendors/<vendor>/<vendor>-notes.md`, where a
  person can state facts about the real setup the testbed could not show;
- `MatterCore.tla`, `ThreatModel.tla`, `Properties.tla`: the agent's copies of
  the library; it may adjust `MatterCore.tla` a little (the threat model and
  the properties stay fixed); `library.diff` shows what it changed, for a
  person to review;
- `<Module>.tla`, `<Module>.cfg`, `model-notes.md`, `journal.md`, `work/`;
- `profile.json`, `sessions/` and `access-audit.md` (host paths the agent
  touched outside what the task allows), as in a profile run.

The model stays light: it contains what the profile established. A fact the
profile did not establish is modeled as the profile leans and listed under
*Assumptions* in `model-notes.md`; alternatives are not modeled, since
boundary exploration settles such facts before and PoC validation checks the
counterexamples after.

## `matterlens check`

Checks the latest finished model of the vendor (`--run <run>` picks one) in
rounds. Each round runs the **check matrix** with TLC:

1. the cfg's structural invariants (the model must pass them);
2. the reachability witnesses (`Never...`), expected to be violated;
3. every security property of `Properties.tla`, once with the home not
   shared, then with each role of the cfg's `SharedRoles` on its own.

Each property is a separate TLC run with one worker, so every violation has
its own shortest counterexample, showing each step's action and what it
changed. `--timeout` limits each TLC run (600 s); `--jobs` how many run at
once.

TLC reports only the shortest counterexample, which can hide other root
causes. So while a property is violated, the next round takes the shortest
counterexample of any property and shared role and hands it to an agent
session ([`repair.md`](../skills/matter-modeling/repair.md)) that:

1. explains the trace and names its root cause in one sentence;
2. labels it a new root cause, the same as an earlier repair reached another
   way (that repair is widened), or a model error;
3. repairs the model with the smallest change a real fix would make, and says
   in one sentence what it changed.

MatterLens rejects the repair (the agent gets a follow-up) when
`Properties.tla`, `ThreatModel.tla` or the cfg's roles changed, the model
dropped `ThreatNext` or one of its actions, a vendor witness's definition changed without a reason
in `repair.json` (allowed only when the witness stated the mechanism being
repaired), the structure fails, a reachability witness is lost (a normal
flow broke), or the same counterexample is still found. When the agent cannot repair a
counterexample (e.g. the violating state is a normal flow's outcome), that
cell is set aside and the next round takes the shortest counterexample of
the others. Checking ends when every property holds apart from set-aside
cells, a repair stays invalid, or after `--max-rounds` (10). It resumes where it
stopped. The repairs only lead to the next counterexample; the findings are
the counterexamples. `--once` runs the matrix on the model as it is, without
the agent.

The model run's own files are not changed. `checking/00/` holds the model and
its matrix (`check/report.md`, `check.json`, one `.trace` per violation); per
repair round `NN/`: the counterexample it started from, the agent's sessions
and `repair.json`, the repaired `model/`, `repair.diff` and its `check/`.

`model-checking-findings.json` / `.md` in the model run list one finding per
round (id `<vendor>-NN`): the trace, its meaning, root cause and the model
assumptions it rests on, the repair that removed it, and what is still
violated at the end.
