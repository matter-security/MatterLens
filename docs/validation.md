# PoC Validation

PoC Validation tests each model-checking finding on the testbed: it carries
out the counterexample trace's steps with the real app, cloud and virtual
devices, and records whether the predicted result happens, as a procedure a
person can follow by hand.

```console
matterlens validation xiaomi --runtime claude --model claude-opus-5-5
```

It needs a model run with `model-checking-findings.json` (from
[`matterlens check`](modeling.md)) and the testbed that profiling uses
(phones, accounts, HTTP Toolkit); it runs the same preflight. It also needs
`chip-exp` built
([`toolbox/matter-chip-exp`](../toolbox/matter-chip-exp/README.md)).

## What it does

One agent works on one finding at a time, in the order of the findings
(`--skip <id>,...` leaves some out). For each finding it maps the trace's
steps to the real system (the app screen, the captured request, the Frida
call, the `vdev` or `chip-exp` command, using `model-notes.md` to connect
each model action to the real API), carries them out, and observes the
device at the end. The orchestration — sessions, resuming, asking a person,
virtual devices, traffic recording, the access audit — is the profiling
orchestrator ([profiling.md](profiling.md)); a "phase" is a finding, and a
session ends it with `phase_done` once the finding's `validation.json` is
written. Later findings see the earlier ones' folders, so a close trace can
reuse a script or a result. After each finding the agent cleans up enough for the next; after
the last it leaves the testbed as `testbed-state.md` describes (devices it
added deleted from the apps, its virtual devices and processes stopped).

The agent follows the [`matter-validation`](../skills/README.md) skill. It
uses the profiling tools (the apps, traffic, Frida, app storage, virtual
devices, chip-tool) plus `chip-exp`, which acts as a Matter controller built
from credentials the agent obtained, to find out what those credentials let a
controller do to a device.

Each finding gets one of four verdicts: `confirmed` (the device-side record
shows the guest's side holds the capability the property forbids),
`not_reproduced` (the real system refused a step the trace needs; the report
names which, and the model assumption or profile fact that did not hold),
`blocked` (the testbed or a tool prevented finishing), or `model_only` (the
trace's root cause lies only in a flow an earlier round's repair added to the
model; not tested, left for a person to judge, who writes the judgement in the
*Review* section of the finding's `report.md`). `confirmed` requires a
direct observation on the device, not merely that the cloud accepted a
request or issued a credential.

A later finding's trace ran on a model that already has the earlier rounds'
repairs; each session's briefing lists them, and the differences from the
trace go into the finding's `differs_from_trace`.

## A validation run

`workspace/<vendor>/validations/<run>/`:

- `model-checking-findings.json`: the findings as of the run's start (frozen);
  `source.json`: the model run they come from and the skipped ids;
- `testbed-initial.md`, `preflight-auto.json`: the testbed at the start;
- `journal.md`: carried from session to session (testbed state, open
  questions);
- per finding `<id>/`: `report.md` (the procedure and the result),
  `validation.json` (the verdict), `scripts/` (Frida scripts, request bodies,
  `chip-exp` manifests and commands, ready to run) and `evidence/` (device
  state and logs, requests, screenshots the report cites);
- `work/`, `devices/`, `sessions/NN-<id>/`: scratch, the run's virtual
  devices, and MatterLens's record of each session, as in a profile run;
- `summary.md`: every finding's verdict, written by MatterLens.

`--run` / `--new`, `--note`, `--print-prompt`, `--session-timeout`,
`--max-sessions` and the testbed `--config` work as for profiling;
`--sessions-per-finding` (4) bounds the sessions spent on one finding before
moving on; `--model-run` picks the model run whose findings to validate.

## The report

`report.md` is written to be reproduced by hand — e.g. to record the result
on video for a vendor report. It gives the setup (accounts, roles, the
virtual device), numbered steps (on which phone or host, what to do, which
script or command to run, what to see afterwards) and the final observation
on the device that shows the result, then how the real steps differed from
the trace and from the profile, and whether each model assumption held.
