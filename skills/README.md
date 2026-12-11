# Skills

Task instructions for the agents of each workflow stage, written in the Agent
Skills format (`SKILL.md` with frontmatter, plus files it refers to).

In an experiment no harness discovers these by itself. MatterLens drops the
frontmatter and anything between `<!-- interactive-only -->` markers, fills
the `{{placeholders}}` (testbed, vendor, session) and sends the result as the
prompt, so every harness and model gets the same text, kept in the run record.

For interactive work, ask Claude Code (or another harness) to follow a
`SKILL.md`, or link the folder into your own `~/.claude/skills/`. The
repository does not register the skills anywhere a harness would find them.

## matter-profiling

Ecosystem Behavior Profiling; how to run it is in
[`docs/profiling.md`](../docs/profiling.md).

```
SKILL.md        goal, testbed, tools, how to work, limits, when to ask a person, files
                and the journal, how a session ends
phases/         static-recon.md, scenario-explore.md, boundary-explore.md,
                consolidation.md: one per phase
scenarios.md    reference scenarios and the two cross-cutting rules
templates/      starting points for the documents the agent writes
```

## matter-modeling

Model Construction (`matterlens model`): turning a profile into a TLA+
vendor model on the library in [`formal_model/`](../formal_model/README.md);
how to run it is in [`docs/modeling.md`](../docs/modeling.md).

```
SKILL.md        goal, inputs, the fixed threat model, modeling rules, how a session ends
phases/         fact-mapping.md (profile facts -> model elements),
                model-construction.md (write the model, check it)
repair.md       the repair prompt of `matterlens check`: explain one counterexample,
                repair its root cause minimally
reference/      library.md (what to use from the library), patterns.md, tlc.md
templates/      Vendor.tla / Vendor.cfg, model-notes.md, journal.md
```

## matter-validation

PoC Validation (`matterlens validation`): testing a model-checking finding
on the testbed; how to run it is in [`docs/validation.md`](../docs/validation.md).

```
SKILL.md        goal, inputs, testbed, tools, how to work, the three verdicts,
                limits, cleanup, files, how a session ends
templates/      report.md (the reproduction procedure and result), journal.md
```

## matter-tool-guides

How to use each testbed tool, shared by every stage. `SKILL.md` holds the index and the rules for every
tool; one guide per tool (`app-code.md`, `traffic.md`, `ui.md`, `frida.md`,
`frida-invoke.md`, `virtual-device.md`, `chip-tool.md`, `chip-exp.md`,
`credentials.md`, `app-storage.md`). Which tools a stage
may use is set in that stage's skill and enforced by the `stages` of each
tool in `toolbox/<tool>/tool.toml`.

The guides teach use on this testbed; installation and internals stay in
`toolbox/<tool>/README.md`.
