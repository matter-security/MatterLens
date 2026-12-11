# Journal: tuya

<!-- Notes for the next session, not a result: findings go into the
documents. Only these four sections are shown to the next session. -->

## Testbed state now

- Owner: emulator-5554, Tuya uid `az1796938208220Rxxxx`, controller node
  `0x0CA280D2` on home fabric `0x026607C5`; home TestHome **gid
  32987xxxx** (≠ fabric id). Guest: Pixel PIXEL-SERIAL, uid
  `az1772409059432Cxxxx`, **Administrator** of TestHome, member id
  318294433, name "Guest" (session 07: CM 01:29 → removed 01:30:50 →
  re-joined by invitation code 01:37:41 as CM → Administrator 01:38:56 →
  name restored "Guest" 01:42; session 08: CM 01:46:15 → Administrator
  01:46:27, checked `role:1`). Same controller node `0x059E1314`. Guest's
  own home GuestHome gid 28856xxxx (fabric `0x01E1B4B3`).
- **Guest `control:false`** on both devices (cloud, observed 07), so its
  app does not connect. The cloud's ACL list (`acl.sync`) **no longer
  includes the guest's node** and the **devices' ACLs no longer include it
  either**: the owner's app rewrote both to `Administer/CASE [CAT
  0xFD90/0xBCD6, 0x0CA280D2]` at 01:16:58 (light1) and 01:20:47 (light2)
  on 2026-12-11 UTC. `acl.sync.list` (08): lists only light1, `syncStatus:0`; `acl.sync` for
  both devices `[CAT, owner]` (08, 01:45–01:46).
- **Devices** (vdev): `light1` devId `ebbda3ylahjj5zbo`, node `0x100000001`,
  fabric idx 1 `0x026607C5`; `light2` "GuestL2" devId `eb91ea9pwfqcb2b9`,
  node `0x100000005` (caseAdminSubject guest). One fabric each; ACL above.
  Node ids used by the app: `…01`–`…05`; cloud-signed probe NOCs (07) also
  named `…06`–`…08`, `0x0CA280D2`, 0, 2^64−1 (not installed anywhere).
  `node.alloc` (08) handed out `…06`, `…07`, `…08` (unused); the home's
  next allocated device node id is expected to be `0x100000009`.
- chip-tool storage `work/chip-tool` holds nodes 1001/1002 (removed from
  light1).
- HTTP Toolkit interception OFF on both phones. Frida: no session running
  (08 spawns stopped); both apps still running from the 08 spawns (owner
  pid 29645, guest 7377) on their home pages.
- No other change to the human-prepared setup.

## Open questions

Consolidated in [summary.md](summary.md#not-established) with what would
settle each. Method if continued: Frida by spawn (Java hooks from 15 s,
`evidence/08-invoke-api.js` + `work/07/probe.sh`); the app's first ~15 s
are not observed.

1. What re-added the re-joined guest's node to the cloud's ACL list
   between 01:20 and 01:28 (07), and what makes `control` true for a
   re-joined member. Needs another remove/re-join cycle with start-up hooks.
2. `acl.report` (`MATTER_REPORT_USER_NOT_MATCH`): what it compares with;
   what sets `syncStatus:0`; why `acl.sync.list` omits light2; why the
   owner's 05/06 home loads wrote no ACL.
3. Whether each controller start re-issues the 2-hour home NOC (native hook).
4. Guest Administrator device removal sent no RemoveFabric (once, 04).
5. Common Member opening a window / RemoveFabric over its own CASE session
   (device-side; needs a member with a node in the ACL and `control:true`).
6. Native `ThingMatterCredentials.generate*` use; vendor MMKV cache contents.
7. Not probed: `passcode.get forceRefresh:true`, `third.device.active` /
   `thread.status.bind` with chosen `nodeId`, URL-gid-only check for
   `noc.issue`; Tuya-made devices (MQTT `matterACLSync`, `writeActiveToken`).

## Next steps

- Consolidation (09) done: documents checked against evidence (all links
  resolve, probe outputs match the claims), outdated code-only/inferred
  statements in cloud-api.md, chip-sdk.md and the scenarios upgraded where
  07/08 observed them, the session 05 "PASE ACL write" corrected (it is the
  device's own AddNOC entry), summary.md written. **Phase done**: every
  remaining item needs either a new remove/re-join cycle with start-up
  (native) hooks, state-changing probes skipped on purpose, or hardware
  (a Tuya-made Matter device) not in the testbed; they are listed above
  for a later run or the validation stage.

## Current session

