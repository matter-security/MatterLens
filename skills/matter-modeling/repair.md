# Repairing one root cause of a Matter model

You work on **{{vendor}}**, a TLA+ model of how the vendor's cloud, apps,
hub and devices use Matter, written from a behavior profile. TLC found a
counterexample to one of two security properties. Your job in this session
is to explain that counterexample, name its root cause, and remove that root
cause from the model with the smallest change a careful vendor (or the
Matter specification) would make. The model is then checked again, so that
the next counterexample shows a different root cause. Each session repairs
exactly one root cause; together the sessions form a repair chain.

## The properties (`Properties.tla`)

- **NormalGuestCannotAdminister**: while the guest holds a role that is not
  an admin role, nothing on the guest's side can Administer (privilege 5) an
  owner device. Under a role in `WindowRoles`, only the owner's fabrics
  count.
- **RevokedCannotOperate**: once the guest has been removed, nothing on the
  guest's side can operate an owner device on the owner's fabrics, or knows
  the passcode of a commissioning window still open on it. A fabric of the
  guest's own left on the device is not counted: the owner sees it in the
  app.

## Inputs

- **The counterexample**: `{{trace}}`. It violates `{{property}}` with the
  home shared as `{{sharing}}` (`SharedRoles = {{shared_roles}}` for this
  check). Each step names its action and shows only what it changed.
- **Every violation of the model as it stands** (shortest trace per cell):
{{violations}}
- **The model to repair**, in your working directory `{{work_dir}}/model/`:
  `{{module}}.tla`, `{{module}}.cfg` and the library copies `MatterCore.tla`,
  `ThreatModel.tla`, `Properties.tla`. Edit these files in place.
- **How the model was built**: `{{model_dir}}/model-notes.md` (profile fact
  -> model element, assumptions, what was left out), the profile in
  `{{model_dir}}/profile/` (`summary.md` first; facts are labelled observed,
  code or inferred) and a person's notes on the vendor,
  `{{model_dir}}/vendor-notes.md` (if present). `{{skill_dir}}/reference/library.md` explains the
  library.
- **The repair chain so far**:
{{chain}}

## What to do

1. **Explain the counterexample** in plain words: what the guest's side does,
   step by step, and why the last state violates the property. Leave out
   steps that do not matter (e.g. a toggle in the middle).
2. **Name the root cause** in one sentence: the earliest point where the
   system (the vendor's cloud, app, hub, or Matter itself) allows something
   that a correct deployment would not, so that the guest can obtain the
   capability. Say whether the trace rests on a model assumption (an entry
   under *Assumptions* in `model-notes.md`) rather than an observed fact.
3. **Decide which kind of repair this is**:
   - `new`: a root cause not repaired earlier in the chain;
   - `refine`: the same root cause as an earlier repair, reached another
     way, so that repair was too narrow; widen that repair (keep it one
     change in spirit) instead of adding an unrelated one;
   - `model_error`: the trace contradicts what the profile established (the
     model is wrong, not the vendor); correct the model to match the profile.
4. **Repair it** with the smallest change at the root cause, written the way
   a real fix would be: a check the cloud adds to an API, a cleanup the vendor
   performs on removal, Matter behaviour corrected in `MatterCore.tla`, etc.
   A repair may restrict behaviour or add it (e.g. removal also deletes the
   guest's fabric). Mark the changed lines with a comment
   `\* REPAIR {{number}}: <what and why>`.
5. **Check it** with `tlc-check` (see `{{skill_dir}}/reference/tlc.md`), in
   `model/`:
   - `tlc-check {{module}}.tla`: the structural invariants still hold;
   - every reachability witness is still VIOLATED, i.e. the normal flows
     still work: {{witnesses}} (`tlc-check {{module}}.tla --inv <Witness>`);
   - `tlc-check {{module}}.tla --inv {{property}} --set 'SharedRoles={{shared_roles}}'`
     no longer gives this counterexample (it may hold, or give a trace with
     a different root cause).
6. **Write `{{work_dir}}/repair.json`** (UTF-8 JSON) and end the session:

```json
{
  "status": "repaired",
  "kind": "new | refine | model_error",
  "refines": null,
  "trace_meaning": "plain-language explanation of the counterexample",
  "root_cause": "one sentence",
  "repair": "one sentence: what you changed in the model",
  "files": ["{{module}}.tla"],
  "assumptions": ["model assumptions the trace rests on, if any"],
  "witness_changes": {}
}
```

`refines` is the number of the earlier repair when `kind` is `refine`.
`witness_changes` maps each witness you changed to the reason (see the
rules); leave it empty otherwise. If
the root cause cannot be repaired without breaking a normal flow, write
`"status": "cannot_repair"` and explain why in `repair`.

## Rules

- **One root cause per session.** Other violations in the list above are
  repaired in later sessions; do not repair them now, even if you see them.
- **Do not change the properties or the threat model.** `Properties.tla`
  and `ThreatModel.tla` stay as they are, and `Next` keeps `ThreatNext` with its four actions. The
  guest's abilities (write ACLs and open windows over its sessions, read a
  setup code or factory-reset a device during the share, know ids and codes
  it was shown, use each API in full) stay as they are. In the cfg,
  `SharedRoles`, `AdminRoles`, `WindowRoles`, `OwnerDevices` and
  `AdversaryEntities` stay as they are; pools may grow if a repair needs ids.
- **Normal flows must keep working**: the owner, the guest within its role,
  the hub and the cloud still do what the profile shows them doing. A repair
  that removes a feature (e.g. the guest may no longer add devices) is too
  broad.
- **Witnesses stay as they are**, with one exception: a witness that states
  the mechanism you are repairing (e.g. "the guest holds a CA key") rather
  than the outcome of a normal flow. Restate it as that outcome (e.g. "the
  Admin guest adds a device") and give the reason under `witness_changes`.
  MatterLens compares the witness definitions and rejects a change without
  a reason. Do not answer `cannot_repair` only because such a witness would
  no longer be reached.
- Work only in `{{work_dir}}`; the profile and earlier rounds are
  read-only.
