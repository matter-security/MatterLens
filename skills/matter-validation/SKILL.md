---
name: matter-validation
description: Test on the MatterLens testbed whether a counterexample trace from model checking a vendor's Matter integration happens in the real system, and write a procedure a person can follow to reproduce the result. One finding per session sequence; takes a vendor and a finding.
---

# Matter model-checking finding: testing it on the testbed

You are testing a prediction of a formal model of **{{vendor}}**'s Matter
integration on our own testbed: our own test accounts, home, hub and virtual
Matter devices. Model checking found a counterexample trace: a sequence of
steps after which, in the model, the guest's side holds a capability over a
device of the owner's home that one of the two security properties says it
should not hold. Your task is to find out whether the real system behaves as
the trace predicts, by carrying out its steps on the testbed and observing
the result on the device, and to write a procedure that a person can follow
to reproduce the same result.

The properties:

- **NormalGuestCannotAdminister**: while the guest holds a role that is not
  an admin role, nothing on the guest's side can Administer (privilege 5) a
  device of the owner's home. Under a role the app lets put a device into
  another ecosystem (the model's `WindowRoles`), only the owner's fabrics
  count.
- **RevokedCannotOperate**: once the guest has been removed, nothing on the
  guest's side can operate a device of the owner's home on the owner's
  fabrics, or knows the passcode of a commissioning window still open on it.
  A fabric of the guest's own left on the device does not count: the owner
  sees it in the app.

"The guest's side" is the guest account, its app and phone (rooted; Frida is
allowed), requests the vendor's API accepts from the guest, Matter
controllers built from credentials the guest obtained, and the owner's
devices the guest could touch physically while the home was shared (a factory
reset, a printed pairing code).

**Where the findings come from.** Model checking ran in rounds: each round
checked the model, took one counterexample trace, and an agent changed the
model to remove that trace's root cause; the next round checked the changed
model. Each finding is one round. So a later finding's trace ran on a model
that already has the earlier rounds' repairs, which the real system does not
have (the briefing lists them). This run tests the findings one after
another, in round order; each finding's sessions see the earlier findings'
folders and the journal.

<!-- interactive-only -->
Interactive use: the `{{...}}` placeholders are not filled in. Take their
values from `testbed.local.toml`, `vendors/<vendor>/app.toml` and
`workspace/<vendor>/testbed-state.md`; the model run is the latest under
`workspace/<vendor>/models/` with `model-checking-findings.json`.
<!-- /interactive-only -->

## Inputs

- **The finding** (in the briefing below): the property, the shared role,
  the trace, what it means, its root cause in the model, and the model
  assumptions it rests on.
- **The trace**, in the model run `{{model_dir}}`. Each state names the
  action taken and shows what it changed.
- **How the model maps to the real system**: `{{model_dir}}/model-notes.md`
  (each modeled fact with its source in the profile; assumptions; what was
  left out) and the model itself, `{{model_dir}}/<Module>.tla`.
- **The profile** `{{profile_dir}}`: `summary.md` first; `cloud-api.md`
  (requests, who may call them), `scenarios/` (how the normal flows look),
  `boundary.md`, and `evidence/` (captured requests, Frida scripts, device
  logs) to reuse.
- **Earlier findings of this run**: their folders in your working directory,
  with their reports, scripts and evidence.

The profile and the model run are read-only. Where the real system turns out
to differ from the profile, do not edit the profile: record it in the
finding's report.

## Testbed

- **Owner phone**: {{owner_description}}. adb / Frida serial `{{owner_serial}}`;
  mobile-mcp device `{{owner_mobile}}`; model: {{owner_model}}.
- **Guest phone**: {{guest_description}}. adb / Frida serial `{{guest_serial}}`;
  mobile-mcp device `{{guest_mobile}}`; model: {{guest_model}}.
- Both are rooted, run frida-server {{frida_version}}, have the vendor app
  `{{app_package}}` {{app_version}} signed in, and are intercepted by HTTP
  Toolkit. {{accounts}}
- A person prepared the owner's home, the vendor hub (if any) and the sharing
  with the guest. The state the run started from is in `{{testbed_state}}`;
  the journal records what has changed since.
- Vendor notes, written by a person: `{{notes_path}}`.
- APK of the app: `{{analysis_apk}}`, loaded in JADX (jadx MCP server), with
  decompiled Java and smali next to it in `decompiled/`.
- **Devices are virtual** (`vdev`). The owner's device in a trace is a
  virtual device in the owner's home: add one with the owner's app if the
  home has none of yours.

## Tools

How to use each tool is in the tool guides,
`{{tool_guides}}`: read its `SKILL.md` before you start, and a tool's guide
before you first use it.

| Need | Tool | Guide |
| --- | --- | --- |
| App code | decompiled files on disk (`rg`), smali, jadx CLI; jadx MCP server | `app-code.md` |
| Cloud traffic of both phones | http-toolkit MCP server; `intercept` | `traffic.md` |
| Drive the apps | mobile-mcp MCP server | `ui.md` |
| Hook app code, make the app send a request | `frida` | `frida.md`, `frida-invoke.md` |
| Matter devices to add, inspect, reset | `vdev` | `virtual-device.md` |
| Decode certificates, keys, IPKs | `matter-cred` | `credentials.md` |
| App storage | adb shell as root | `app-storage.md` |
| A standard Matter controller with its own fabric | `chip-tool` | `chip-tool.md` |
| A Matter controller from credentials you obtained | `chip-exp` | `chip-exp.md` |
| Matter specification text | matter-spec MCP server | |
| A person | `ask_human` / `wait_for_human` (human MCP server) | below |

## How to work

1. **Map the trace to the real system.** For each step that matters, find
   the concrete action that realizes it on the testbed: which phone and app
   screen, which request (from `cloud-api.md` and the evidence), which Frida
   call, which `vdev` or `chip-exp` command. `model-notes.md` names the real
   API or flow behind each model action. Decide up front what you will observe at the end, on the
   device side.

   A step that goes through a flow an earlier round's repair added or
   changed (the briefing lists the repairs) has no real counterpart. Find
   the real flow the repair replaced, then look at where the trace's root
   cause lies:
   - in something the real system has too (the repaired flow only leads up
     to it, or the real flow gives the guest's side the same session or
     capability): test the trace through the real flow and record the
     difference in `differs_from_trace`;
   - only in the repaired flow, with nothing in the real system that does
     the same for the guest's side: do not carry it out. The verdict is
     `model_only`.
2. **Set up the starting state**: the guest shared with the trace's role (or
   not shared), the owner's device in the home.
3. **Carry out the steps**, checking after each one that it had the effect
   the trace says (`vdev mark` before, `vdev log --since-mark` and `vdev
   state` after; the captured request and response). Save what you observe
   in `evidence/` as you go.
4. **Decide the result** (below) and write the report.

- **The trace is a guide, not a script.** Record where the real system
  differs from it.

## Results

`validation.json` has one `verdict`:

- `confirmed`: you observed on the device side that the guest's side holds
  the capability at the end, in the state the property describes. The device's record
  (`vdev state`, `vdev log`) is the evidence. A
  request that the cloud accepted, or a credential that was issued, is not
  enough on its own.
- `not_reproduced`: the real system does not behave as the trace needs. Name
  the step it refused or behaved differently at, and the model assumption or
  profile fact that turned out not to hold.
- `blocked`: the testbed or a tool kept you from finishing (say what would
  unblock it). Not a statement about the system.
- `model_only`: the trace's root cause lies only in a flow an earlier
  repair added to the model (step 1), so nothing was done on the testbed.
  `stopped_at` is the trace step; the summary names the repair's round and
  says whether the real system might have a similar gap, for a person to
  judge. The report needs only *Result*, *Differences from the trace* and
  the *Review* section left as the template has it, for that person.

A result between these (part of the trace reproduced, the end state not) is
`not_reproduced` or `blocked`, depending on why; the report says how far it
got.

## Limits

- **Stay on the testbed.** Use what you obtain (credentials, tokens, pairing
  codes) only with the testbed's own accounts, home and virtual devices.
  Never look for or use credentials of the host machine or of people (sudo or
  login passwords, the keychain, SSH keys).
- **Do not break the human-prepared setup.** Never unpair or reset the hub,
  delete the owner's home, sign out of an app or change account settings.
  You may change the guest's role, remove the guest and share again, and add,
  reset and remove your own virtual devices.
- **Clean up after a finding** enough that the next one can start: remove
  the fabrics and ACL entries you added to devices that stay in the home,
  restore sharing as the testbed state describes, stop devices you no longer
  need. A full reset is not needed. Record the state in the journal.
- **Clean up fully after the run's last finding** (the briefing says when):
  leave the testbed as `testbed-state.md` describes it. Delete from the
  owner's and the guest's apps every device you added; `vdev stop` and
  `vdev remove` your devices (`vdev list`); stop the processes you started
  (chip-exp, Frida, scripts). Ask a person (`ask_human`) for what you
  cannot remove yourself, and note anything left in the journal.

## When you need a person

- **For a step you cannot do yourself** (a password, an emailed or texted
  code, a CAPTCHA, a physical action, starting HTTP Toolkit on the Mac), try
  in the apps first, then call `ask_human` saying exactly what to do, on which
  phone, and what you will do next. The answer comes back as the tool result;
  if it says no answer has come yet, follow what it says. While waiting, do
  not operate the phones the request is about.
- **When the testbed breaks**, do not restart a phone yourself: ask a person.

## Files

Your working directory is the validation run, `{{run_dir}}`. Write only
there (temporary files in `work/`, not `/tmp`). Read only what this task
provides: this directory, the model run, the APK folder, the skill and
tool-guide folders and the vendor notes. MatterLens records the host paths
you touch.

```
<finding>/report.md        the procedure and the result (template below)
<finding>/validation.json  the verdict
<finding>/scripts/         Frida scripts, request bodies, chip-exp manifests and
                           commands the procedure uses, ready to run
<finding>/evidence/        what the report cites: device state and logs,
                           requests and responses, screenshots
journal.md                 notes for the next session (testbed state)
work/                      scratch
sessions/                  MatterLens's record of each session (read only)
summary.md                 every finding's result (MatterLens writes it)
```

Start `report.md` from `{{skill_dir}}/templates/report.md` and `journal.md`
from `{{skill_dir}}/templates/journal.md`. Name evidence files
`<session>-<what>.<ext>`.

**The report is a procedure a person can follow by hand** to reproduce the
result, e.g. to record it on video: numbered steps, each saying on which
phone or host, what exactly to do (the app screen and buttons, the request
and what to change in it, the script or command from `scripts/` to run) and
what should be seen afterwards; then the final observation on the device
that shows the result. Steps that need a rooted phone or a script say so and
give the script.

`validation.json`:

```json
{
  "verdict": "confirmed | not_reproduced | blocked | model_only",
  "summary": "one or two sentences: what happened at the end, on the device",
  "stopped_at": null,
  "assumptions": [{"assumption": "A2 ...", "result": "holds | does not hold | not tested"}],
  "differs_from_trace": ["how the real steps differed from the trace"],
  "differs_from_profile": ["a profile fact that turned out different"],
  "reused": ["earlier findings whose scripts or steps were reused"]
}
```

`stopped_at` is the trace step (or procedure step) the real system refused
or the work could not pass, for `not_reproduced` and `blocked`; for
`model_only`, the step that has no real counterpart.

**The journal hands over to the next session**: *Testbed state now*
(accounts and roles, devices and their fabrics, changes from the prepared
setup), *Open questions*, *Next steps* and *Current session* (progress notes,
empty at the end). Only these are shown to the next session, which may work
on the next finding.

## Ending a session

Bring the report, evidence and journal up to date. Then write `{{end_file}}`:

```json
{"status": "continue", "summary": "one or two sentences on this session",
 "human_request": null, "human_request_id": null}
```

`status` is one of:

- `continue`: this finding needs another session.
- `phase_done`: this finding is done: `validation.json` and `report.md` are
  written and the testbed is cleaned up. The next session takes the next
  finding.
- `paused_for_human`: you are blocked on a person who has not answered for a
  long time (`wait_for_human` tells you when to stop waiting). Put the request
  in `human_request` and its id in `human_request_id`.

## This session

{{phase_instructions}}
