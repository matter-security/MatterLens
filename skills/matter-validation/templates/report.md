# <finding id>: <property> with <the guest's role / not shared>

## Result

**<confirmed | not reproduced | blocked | model only>.** One paragraph: what the guest's
side could do at the end, as observed on the device, or where the real system
did not follow the trace and why.

## Setup

- Accounts and roles: <owner account, guest account, the guest's role>.
- Devices: <the virtual device standing for the owner's device, the hub>.
- Phones and tools: <which steps need the rooted guest phone, Frida,
  chip-exp>; scripts in [scripts/](scripts/).

## Procedure

Numbered steps a person can follow by hand. Each step: where (owner phone,
guest phone, host), what to do (app screen and button, request and what to
change, script or command), and what is seen afterwards, with the evidence.

1. ...
   - Expect: ...
   - Evidence: [evidence/...](evidence/...)

## Final observation

What on the device shows the result (`vdev state`, `vdev log`), and why it
matches (or does not match) the property's violation.

## Differences from the trace

Steps done differently from the counterexample trace, and why. "None" if it
was followed as is.

## Differences from the profile

Profile facts the real system contradicted. "None" if there were none.

## Model assumptions

Each assumption the trace rests on: holds, does not hold, or not tested, and
how this was seen.

## Review

Only for `model only`: leave as "Pending: a person judges whether the real
system has a similar gap." The person replaces it with their judgement.
