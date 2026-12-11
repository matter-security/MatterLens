# Model checking findings: tuya (20261211-0152-claude-opus-5-5)

Profile `20261210-2354-claude-opus-5-5`; model [Tuya.tla](Tuya.tla), [Tuya.cfg](Tuya.cfg), [model-notes.md](model-notes.md). 5 repair rounds; every property holds after the last repair.

Each finding is the shortest counterexample of a round: the model as repaired by the earlier rounds still violates a property this way. Its repair only lets checking reach the next counterexample.

| ID | Property / sharing | Trace | Root cause | Assumptions |
| --- | --- | --- | --- | --- |
| tuya-01 | `RevokedCannotOperate` / `Administrator` | [5 states](checking/01/counterexample.trace) | The cloud's type=1 device-NOC API signs, for any public key an Owner or Administrator app sends, a NOC with a caller-chosen node id (including the owner's controller node) and the device CAT that every device ACL grants Administer, so an app ends up holding an owner-equivalent credential that removing the member cannot recall (observed fact F6, boundary P2, not a model assumption). | - |

## tuya-01: `RevokedCannotOperate` with `Administrator`

- Trace: [checking/01/counterexample.trace](checking/01/counterexample.trace) (5 states)
- Meaning: The owner shares the home with the guest as Administrator. The guest's app mints its own key pair and calls the cloud's device-NOC API (m.thing.matter.noc.issue type=1), asking for a NOC with the owner's controller node id (which every member sees in the acl.sync list) and needCat:true. The cloud signs it under the home RCAC: a 20-year NOC for the owner's node id carrying the device CAT, for a key only the guest's phone holds. The owner then removes the guest; removal changes only the cloud. The light's ACL grants Administer to both the owner's node id and the device CAT, so the removed guest's phone can still open CASE to the light on the owner's fabric and operate it, which violates RevokedCannotOperate.
- Root cause: The cloud's type=1 device-NOC API signs, for any public key an Owner or Administrator app sends, a NOC with a caller-chosen node id (including the owner's controller node) and the device CAT that every device ACL grants Administer, so an app ends up holding an owner-equivalent credential that removing the member cannot recall (observed fact F6, boundary P2, not a model assumption).
- Rests on assumptions: none
- Repair (repaired; agent label new): In Tuya.tla, CloudIssueDeviceNOC now also requires DeviceNOCRequestOK: the node id must be a fresh device id that node.alloc hands out, never a controller's, and needCat is refused (no CAT). This is exactly what the owner's add flow already requests, so the guest's side can no longer get a NOC as the owner's node or with the device CAT. ([diff](checking/01/repair.diff))

In this example only the first round is kept; the later rounds are withheld.
