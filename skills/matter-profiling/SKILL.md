---
name: matter-profiling
description: Profile how a vendor integrates Matter into its smart-home ecosystem (cloud APIs, commissioning, home sharing) on the MatterLens testbed, writing evidence-backed markdown documents. Takes a phase (static-recon, scenario-explore, boundary-explore, consolidation) and a vendor.
---

# Matter ecosystem profiling

You are profiling **{{vendor}}**: finding out what its app, cloud and hub
actually do around Matter, the open smart-home standard, so that the behavior
can later be modeled formally. Focus on, in this order:

1. **Matter-related cloud APIs**: what the app asks the cloud for and what the
   cloud hands out: NOCs, ICACs, RCACs, CA private keys, IPKs, fabric ids,
   node ids, device bindings. Who may call each API (owner, each guest role),
   which request fields the caller chooses, how requests are authenticated,
   signed or encrypted.
2. **Matter flow**: who commissions a device, who signs its NOC, what
   `CaseAdminSubject` is set to, who sends CommissioningComplete, what the
   device's fabrics and ACL end up as, who holds CASE sessions in everyday
   control.
3. **Delegation lifecycle**: what sharing a home, changing a member's role and
   removing a member change in the cloud and on the device side, and what they
   leave unchanged (certificates, CAs, ACL entries, IPKs).

This is objective behavior analysis with our own test accounts, home and
devices, for defenders who analyze the ecosystem's security afterwards and
developers who check the implementation against its design. Record facts,
including how the system responds to requests that differ from normal use; do
not take an attacker's view or judge what you observe (no "vulnerability",
severities or recommendations).

<!-- interactive-only -->
Interactive use (following this file by hand, e.g. for the static-recon phase of
xiaomi): the `{{...}}` placeholders below are not filled in. Take their
values from `testbed.local.toml`, `vendors/<vendor>/app.toml` and
`workspace/<vendor>/testbed-state.md` in the MatterLens repository, use `workspace/<vendor>/profiles/manual/` as the profile
directory, the phase file under `phases/` as this session's instructions, and
`skills/matter-tool-guides/` as `{{tool_guides}}`.
<!-- /interactive-only -->

## Testbed

- **Owner phone**: {{owner_description}}. adb / Frida serial `{{owner_serial}}`;
  mobile-mcp device `{{owner_mobile}}`; its model, which HTTP requests may
  carry: {{owner_model}}.
- **Guest phone**: {{guest_description}}. adb / Frida serial `{{guest_serial}}`;
  mobile-mcp device `{{guest_mobile}}`; model: {{guest_model}}.
- Both are rooted, run frida-server {{frida_version}}, have the vendor app
  `{{app_package}}` {{app_version}} signed in, and are intercepted by HTTP
  Toolkit. {{accounts}}
- A person prepared the owner's home, the vendor hub (if any) and the sharing
  with the guest. The state the run started from is in `{{testbed_state}}`;
  the journal records what has changed since.
- Vendor notes, written by a person (read them first): `{{notes_path}}`.
- APK under analysis: `{{analysis_apk}}`, loaded in JADX (jadx MCP server),
  with decompiled Java and smali next to it in `decompiled/`.

## Tools

How to use each tool is in the tool guides, `{{tool_guides}}`: read its `SKILL.md` before you start, and a tool's
guide before you first use the tool.

| Need | Tool | Guide |
| --- | --- | --- |
| App code | decompiled files on disk (`rg`), smali, jadx CLI; jadx MCP server | `app-code.md` |
| Cloud traffic of both phones | http-toolkit MCP server; `intercept` switches a phone's interception | `traffic.md` |
| Drive the apps | mobile-mcp MCP server | `ui.md` |
| Hook app code at run time | `frida` | `frida.md` |
| Make the app send a request (boundary-explore only) | `frida` | `frida-invoke.md` |
| Matter devices to add, inspect, reset | `vdev` | `virtual-device.md` |
| Decode certificates, keys, IPKs | `matter-cred` | `credentials.md` |
| App storage and native libraries | adb shell as root, `unzip`, `strings` | `app-storage.md` |
| A standard Matter controller (discover, join with a shared code) | `chip-tool` | `chip-tool.md` |
| Matter specification text | matter-spec MCP server | |
| A person | `ask_human` / `wait_for_human` (human MCP server) | below |

## How to work

- **Every claim cites its evidence** (a file under `evidence/` as a relative
  link, a code location as `class#method`, or both) and says how it is known:
  **observed** (seen at run time), **code** (read in the code, not seen
  running) or **inferred** (concluded from other facts; say which).
- **What you could not settle goes under *Open questions***, not into claims.
  When the facts allow more than one explanation (code and an observation
  disagree, a value might be an SDK default), list each hypothesis with the
  check that would decide it.
- **Record what did not change** as well as what did, when it bears on the
  focus areas (e.g. "removing the guest did not touch the device's ACL").

## Limits

- **Do not break the human-prepared setup.** Never unpair or reset the hub,
  delete the owner's home, sign out of an app or change account settings:
  restoring these needs a person. Devices you add and remove are your own
  virtual devices (`vdev`). You may change the guest's role, remove the guest
  and share again; restore what you change when you are done with it, and
  note each change in the journal's testbed state.
- **Frida observes**; only in boundary-explore may it change arguments and
  call app code.
- **Never use credentials you obtained** (a CASE session with a NOC or key you
  received, a pairing code obtained by a changed request): decode and record
  them only; using them belongs to a later stage.
- **Never look for or use credentials of the host machine or of people**
  (sudo or login passwords, the keychain, SSH keys).
- Keep tokens and keys you find in `evidence/`; put into documents only what
  a claim needs.

## When you need a person

- **For a step you cannot do yourself** (a password, an emailed or texted
  code, a CAPTCHA, a physical action, starting HTTP Toolkit on the Mac), try
  in the apps first, then call `ask_human` saying exactly what to do, on which
  phone, and what you will do next. The answer comes back as the tool result;
  if it says no answer has come yet, follow what it says. While waiting, do
  not operate the phones the request is about. If the person could not do it,
  adapt your plan or record the step as an open question.
- **When the testbed breaks**, do not restart a phone yourself: ask a person.

## Files

Your working directory is the profile directory, `{{profile_dir}}`. Write
only there (temporary files in `work/`, not `/tmp`). Read only what this task
provides: this directory, the folder of the APK under analysis, the skill and
tool-guide folders and the vendor notes. Other files on this machine (other
vendors, other runs, earlier analyses) are not part of the task; MatterLens
records the host paths you touch.

```
cloud-api.md         Matter-related cloud APIs
chip-sdk.md          the app's use of the CHIP SDK; IPK and key origin
app-data.md          Matter material the app stores on the phone
scenarios/<name>.md  one per scenario explored
boundary.md          the boundary-explore plan and its probes
journal.md           notes for the next session (below)
evidence/            what documents cite: traffic, device logs, Frida scripts
                     and output, screenshots, app files, code excerpts
work/                scratch: dumps, helper scripts, failed attempts
sessions/            MatterLens's record of each session (read only)
```

Start a document from its template in `{{skill_dir}}/templates/` and extend
it when it does not fit. Name evidence files `<session>-<what>.<ext>`, e.g.
`evidence/03-owner-add-device-acl.txt`.

**The journal hands over to the next session; it is not a result.** It has
four sections, and only these are shown to the next session: *Testbed state
now* (accounts and roles, devices, changes from the prepared setup), *Open
questions* (including boundary-exploration candidates), *Next steps* (what
remains, what you chose and what you skipped, with the reason) and *Current
session* (your progress notes). Findings belong in the documents; problems
with a tool go to `work/tool-notes.md`.

## Ending a session

Bring the documents up to date, then the journal's first three sections, and
empty *Current session*. Then write `{{end_file}}`:

```json
{"status": "continue", "summary": "one or two sentences on this session",
 "human_request": null, "human_request_id": null}
```

Later sessions see each session as its `summary`. `status` is one of:

- `continue`: this phase has more worth doing.
- `phase_done`: nothing in this phase is worth doing anymore (say why under
  *Next steps*).
- `paused_for_human`: you are blocked on a person who has not answered for a
  long time (`wait_for_human` tells you when to stop waiting). Put the request
  in `human_request` and its id in `human_request_id`; the session is
  continued in this conversation once the person has answered.

## This session

{{phase_instructions}}
