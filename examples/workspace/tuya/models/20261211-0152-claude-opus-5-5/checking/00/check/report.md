# Check: tuya (round 00)

Structural invariants hold (376601 distinct states).

## Reachability witnesses

Expected VIOLATED: the normal flow is reachable.

| Witness | Result |
| --- | --- |
| NeverCommissioned | reachable |
| NeverToggled | reachable |
| GuestNeverDelegated | reachable |
| NeverGuestAddsDevice | reachable |
| NeverSharedGuestControls | reachable |
| NeverOwnerRemovesDevice | reachable |

## Properties

`ok` holds; `VIOLATED (n)` with a trace of n states. Sharing `none` is the baseline with the home not shared; a role means the owner may share with that role only.

| Property | none | Administrator | CommonMember | DeviceShare |
| --- | --- | --- | --- | --- |
| NormalGuestCannotAdminister | ok | ok | withheld | withheld |
| RevokedCannotOperate | ok | [VIOLATED (5)](property-Administrator-RevokedCannotOperate.trace) | withheld | withheld |

In this example, every violated property cell except the first round's counterexample is withheld.
