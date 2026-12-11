# Validation: tuya (20261211-0311-claude-opus-5-5)

Findings of model run `20261211-0152-claude-opus-5-5`.

| ID | Property / sharing | Verdict | Summary |
| --- | --- | --- | --- |
| [tuya-01](tuya-01/report.md) | `RevokedCannotOperate` / `Administrator` | confirmed | After the owner removed the guest (cloud then refused the guest's NOC request with PERMISSION_DENIED), a chip-exp controller built from the 20-year NOC the guest had obtained as Administrator (owner's node id 0x0CA280D2 + CAT 0xFD90/0xBCD6, for a key only the guest side holds) opened CASE to the owner's light on the home fabric 0x026607C5, read its ACL and toggled it on; vdev t01-light recorded the sessions, the Toggle (Success) and OnOff changing to true. |
