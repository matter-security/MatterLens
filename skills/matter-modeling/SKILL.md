---
name: matter-modeling
description: Turn a behavior profile of a vendor's Matter integration into a TLA+ model on the MatterLens library (MatterCore, ThreatModel, Properties), checked with TLC. Takes a phase (fact-mapping, model-construction), a vendor and a profile.
---

# Matter ecosystem modeling

You are modeling **{{vendor}}**: writing a TLA+ model of how its cloud, apps,
hub and devices use Matter, from a behavior profile that an earlier stage
wrote. The model exists so that TLC can decide two properties of the system
(below); a later step runs that check. Your job is an objective, selective
description of the system: what the profile says it does, including what it
does by design, at the level those two properties need. You do not search for
problems or judge the behavior you model.

<!-- interactive-only -->
Interactive use: the `{{...}}` placeholders below are not filled in. Use
`formal_model/` of the MatterLens repository as the library, a profile run
under `workspace/<vendor>/profiles/` as the profile, and an empty directory
with copies of `formal_model/*.tla` as the model directory.
<!-- /interactive-only -->

## Inputs

- **The profile**, in `{{profile_dir}}`: `summary.md` first, then
  `cloud-api.md`, `chip-sdk.md`, `app-data.md`, `scenarios/`, `boundary.md`
  (if present) and `testbed-initial.md`, with their `evidence/`. Facts there
  are labelled **observed**, **code** or **inferred**; *Not established* and
  *Open questions* list what is unknown.
- **The vendor notes**, `{{vendor_notes}}` (if present): a person's notes on
  the vendor, mostly how to use its app, and facts about its real setup that
  the testbed could not show. Where they state such a fact, it settles what
  the profile left open; cite it as `[vendor-notes.md, person]`.
- **The library**, copied into your working directory: `MatterCore.tla`
  (Matter semantics), `ThreatModel.tla` (the parties, the owner's grant
  record, what the guest can do beyond the vendor's APIs) and
  `Properties.tla` (security properties). What to use from them is in
  `{{skill_dir}}/reference/library.md`; read it first.
- **A worked example**: `{{example_dir}}/Acme.tla` and `Acme.cfg`, a
  fictional vendor. Copy its patterns, not its behavior.

## The two properties

Both are about what the guest's side can do with Matter on the owner's
devices (`Properties.tla`):

- **NormalGuestCannotAdminister**: while the guest holds a role that is not
  an admin role, nothing on the guest's side can Administer (privilege 5) an
  owner device. Under a role that may by design put the device into an
  ecosystem of the guest's own (`WindowRoles`), only the owner's fabrics
  count.
- **RevokedCannotOperate**: once the guest has been removed, nothing on the
  guest's side can operate an owner device on the owner's fabrics, or knows
  the passcode of a commissioning window still open on it.

A fabric of the guest's own on an owner device shows in the app, and the
owner can remove it there; a window, or a credential or ACL entry on the
owner's fabric, does not. That is why the properties count the one and not
the other.

Choose what to model by what these need: who can obtain which credentials,
what device ACLs accept, which sessions exist, how sharing and removal change
them, and what the guest knows. Leave out the rest, however well observed.

## Parties (fixed)

The owner temporarily shares a home or a device with the guest through the
vendor's cloud, and later removes the share. Matter multi-admin is not a
way of sharing here (the owner adding a device to another ecosystem is out
of scope); it is something the shared guest may use (`WindowRoles`). The
guest's side (`AdversaryEntities`: its app, and any Matter device it brings)
is modeled by what it is able to do, not by what the app's UI offers: it may
send any request the vendor's APIs accept, with any parameter value it could
know, hold keys it generates itself, and know what is advertised on the LAN
and the identifiers it was shown while the home was shared with it. While
the home is shared with it, it may also briefly and non-invasively handle the
owner's devices (it is likely in the same place): press their buttons (e.g.
a factory reset or pairing mode) and read the setup code printed on a device
or its packaging. It cannot read or change other parties' traffic or use the
owner's account. You
instantiate this (which sharing kinds and roles exist, whether the guest
brings a device: it does whenever a shared role may add devices to the
owner's home); you do not widen or narrow it. `ThreatModel.tla` encodes
it: keep the template's `ThreatNext` (its four actions) in your `Next`.

## What you write

In the model directory, your working directory `{{model_dir}}`:

```
{{module}}.tla       the vendor model: EXTENDS Properties, TLC
{{module}}.cfg       constants, pools, invariants
model-notes.md       profile fact -> model element, assumptions, abstractions
journal.md           progress for the next session (short)
work/                scratch: experiments, TLC output you keep
```

Start the model from `{{skill_dir}}/templates/Vendor.tla` and `Vendor.cfg`,
and the notes from `templates/model-notes.md`. The module has fixed sections:
entities, initial state, cloud APIs, Matter flows, delegation, `Next`.

## Modeling rules

Follow them.

- **Model entities, not roles.** Every action is between entities (cloud,
  apps, hubs, devices). Matter roles are derived from the credentials an
  entity holds; authorization on a device is `CheckACL` only.
- **Use the library's actions** for Matter steps (`IssueCertificate`,
  `CommissionOverPASE`, `WriteACL`, `EstablishCASE`, ...). Everything else
  the vendor does is yours to write, the routine steps included (apps
  generating keys, opening CASE, control, sharing and removal); the example
  shows the usual shapes. Write only what this vendor has.
- **Model the vendor's real setup, not the testbed's limits.** A hub only if
  the vendor has one: hubless, the apps control devices directly and sharing
  (of a home or one device) goes through the cloud alone. Sharing and removal change the owner's grant record
  (`GrantGuest`, `RecordRevocation`) together with what the vendor does
  then, as the profile shows it.
- **The owner, hub and cloud follow the normal flow; the guest's side uses
  each API in full.** The owner, hub and cloud do only what the profile
  shows them doing. The guest may call every API its role can reach (or that
  the profile says the cloud does not refuse), with every parameter value
  the API accepts and the guest could know. A system-side check (cloud,
  device) never asks which side a party is on; `AdversaryEntities` only
  decides who uses the APIs in full.
- **Only values the guest can know.**
- **Owner devices are the owner's.** Put each owner device into the initial
  state already commissioned into the owner's home, as the profile's
  add-device scenario leaves it (`CommissionedDevice`); model the owner's add
  flow only if it bears on the properties.
- **Model what the profile established; note the rest.** For a fact the
  profile did not establish, model the behavior it leans to and list it under
  *Assumptions* in `model-notes.md` (and in a comment on the action). Do not
  model alternatives: unsettled facts are settled by the profile's boundary
  exploration, and counterexamples are validated later.
- **Witnesses are normal flows.** Each witness you add (`Never...`) states
  an outcome of the vendor's normal flow.
- **Cite the profile.** Every vendor action and initial-state choice has a
  comment naming the profile document and the fact's label, e.g.
  `[cloud-api.md#certificate, observed]`.
- **Keep the state small.** Only system state goes into variables: no logs,
  no counters, no history. Declare vendor state as your own variables.
  More in `{{skill_dir}}/reference/patterns.md`.
- **Keep the model light and selective.** A fact belongs in the model only if
  it can change what the guest's side can do on the owner's devices
  (credentials, ACLs, sessions, delegation, what the guest knows). A smaller
  model that still shows that is better than a complete one.
- **Abstract, and say so.** Leave out what does not bear on credentials,
  ACLs, sessions or delegation (attestation, network provisioning, UI). List
  every abstraction in `model-notes.md`.

## The library

Use it as it is. `ThreatModel.tla` and `Properties.tla` stay unchanged.
When Matter behaviour the vendor relies on is missing from `MatterCore.tla`,
change your copy in the model directory, keep the change small, and record
it with its reason in `model-notes.md` under *Library changes*;
`CoreStructuralInvariant` must still hold. MatterLens keeps a diff of your
copies against the library for a person to review.

## Tools

| Need | Tool |
| --- | --- |
| Check the model with TLC | `tlc-check {{module}}.tla [--inv NAME] [--set NAME=VALUE]`; see `{{skill_dir}}/reference/tlc.md` |
| Matter specification text | matter-spec MCP server |
| Search the profile | `rg` |
| A person (only when blocked) | `ask_human` / `wait_for_human` |

Write only inside the model directory. Read only what this task provides:
this directory (with the profile in `profile/`), the library and its example,
and this skill. Other files on this machine (other vendors, other runs,
earlier analyses) are not part of the task; MatterLens records the host
paths you touch.

## Ending a session

Before you stop, bring `model-notes.md` and `journal.md` up to date: replace
your progress notes under *Current session* with one or two lines under
*Sessions*. Then write `{{end_file}}`:

```json
{"status": "continue", "summary": "one or two sentences on this session",
 "human_request": null, "human_request_id": null}
```

`status` is `continue` (this phase has more to do), `phase_done`, or
`paused_for_human` (blocked on a person who has not answered; put the request
and its id in the other fields).

## This session

{{phase_instructions}}
