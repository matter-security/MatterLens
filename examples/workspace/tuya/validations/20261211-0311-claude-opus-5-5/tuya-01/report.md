# tuya-01: RevokedCannotOperate with the guest as Administrator

## Result

**Confirmed.** While an Administrator of TestHome, the guest's app asked the
cloud's device-NOC API (`m.thing.matter.noc.issue`, `type=1`) for a NOC with
the **owner's controller node id `0x0CA280D2`** and `needCat:true`, for a
key pair only the guest side holds. The cloud signed a 20-year NOC under the
home RCAC for node `0x0CA280D2` with CAT `0xFD90/0xBCD6`. The owner then
removed the guest; from that moment the cloud refused the guest
(`PERMISSION_DENIED`), and nothing changed on the light. A Matter controller
on the host built from that NOC (`chip-exp`) then opened CASE sessions to
the owner's light on the owner's fabric `0x026607C5`, read its ACL and sent
`OnOff.Toggle` (Success): the light turned **on**. The device's log
records the CASE peer as node `0x0CA280D2` + CAT `0xFD90/0xBCD6` from the
host's address, i.e. not the owner's phone (whose CASE identity is node
`0x0CA280D2` + CAT `0xDC54/0xE575` from the emulator's address). The removed
guest side operates, and holds Administer on, a device of the owner's home
on the owner's fabric, and the owner cannot see this in the app (no new
fabric; the credential impersonates the owner's own node).

## Setup

- Accounts and roles: owner "Owner Matter" (Android emulator
  `emulator-5554`), guest "Guest" (Pixel 8 Pro `PIXEL-SERIAL`), the guest an
  **Administrator** of the owner's home TestHome (gid `32987xxxx`, Matter
  fabric `0x026607C5`, RCAC id `0xCACACACA00000001`). No hub.
- Devices: virtual On/Off light `t01-light` (`vdev`), added by the owner's
  app in this session; in the app it is called "Light123" (Living Room) —
  the **online** one; an older offline "Light123" is a profiling leftover.
  Device node id on the home fabric: `0x100000009`.
- Phones and tools: step 3 needs the **rooted guest phone** and Frida
  (spawning the app with [scripts/invoke-api.js](scripts/invoke-api.js),
  reused from the profile's boundary exploration), so that the request goes
  out with the guest app's own session, signature and encryption. Steps 2
  and 6–7 run on the host (`openssl`, `chip-exp`). Scripts in
  [scripts/](scripts/). No virtual device code was changed.

## Procedure

1. **Owner phone — add the owner's light.** Host: `vdev create t01-light;
   vdev start t01-light` (prints the manual pairing code). Owner app: Home →
   **+** (top right) → **Add Device** → **Enter Setup Code** → type the code
   → **Next** → **Add Anyway** on "Uncertified Device" → "1 device(s) added
   successfully".
   - Expect: `vdev state t01-light` shows one fabric `0x26607C5` (label
     Tuya, NOC node `0x100000009`) and ACL `Administer/CASE [CAT
     0xFD90/0xBCD6, node 0x0CA280D2, node 0x059E1314]`; the owner's CASE
     session from node `0x0CA280D2`.
   - Evidence: [state](evidence/01-light-state-after-owner-add.json),
     [log](evidence/01-light-log-owner-add.txt) (owner CASE subject `node
     0x0CA280D2 + CAT 0xDC54/0xE575`, from `fe80::3458:…`).
2. **Host — the guest side makes its own key pair** (trace state 3,
   `AppGenerateKey`): `scripts/make-csr.sh` writes
   `guest-host-key.pem` and a PKCS#10 CSR (`guest-host.csr.b64`). Put the
   CSR into `post.pubKey` of
   [scripts/g-noc1-ownernode-needcat.json](scripts/g-noc1-ownernode-needcat.json)
   (already done for the key in `scripts/`).
3. **Guest phone (rooted, Frida) — ask the cloud for a device NOC for the
   owner's node with the device CAT** (trace state 4,
   `CloudIssueDeviceNOC`). The guest must be an Administrator of
   TestHome.
   - Host, terminal A: `adb -s PIXEL-SERIAL shell am force-stop
     com.tuya.smart`, then
     `(sleep 70) | frida -D PIXEL-SERIAL -f com.tuya.smart -l
     tuya-01/scripts/invoke-api.js -q -t 60 2>&1 | tee guest.out`
     (run in the foreground; a backgrounded `frida … -o file` exited right
     after spawning here). The script arms its hooks 15 s after the spawn.
   - Host, terminal B, after ~20 s: `tuya-01/scripts/probe.sh
     PIXEL-SERIAL tuya-01/scripts/g-noc1-ownernode-needcat.json`.
     The app sends `m.thing.matter.noc.issue` v1.0 with `setGid(32987xxxx)`
     and post `{gid:"32987xxxx", pubKey:<CSR>, type:1,
     options:"{\"matterNodeId\": 211976402, \"needCat\": true}"}` —
     `211976402` = `0x0CA280D2`, the owner's controller node id (every
     member sees it in `m.thing.device.matter.acl.sync`). This is the
     commissioning request of `MatterNocChainIssuer`, with the node id and
     `needCat` changed.
   - Expect: `### RESULT … success=true` with `nodeId:211976402`,
     `fabricId:40241093`, `noc`, `rcac`. `matter-cred cert <noc>`: NOC
     subject node `0x0CA280D2`, fabric `0x026607C5`, **CAT `0xFD90BCD6`**,
     issuer RCAC `0xCACACACA00000001` (no ICAC), valid 2026-12-11 →
     2046-12-06, public key = the CSR's key. The RCAC is byte-identical to
     the light's trusted root.
   - Evidence: [request/answer](evidence/01-guest-noc1-ownernode-needcat.out),
     [decoded](evidence/01-guest-noc-decoded.txt).
4. **Host — build the controller credentials.** `scripts/make-manifest.py
   <file with the answer>` writes
   [scripts/guest-owner-node-noc.json](scripts/guest-owner-node-noc.json)
   (NOC mode: RCAC, NOC, the host key, epoch IPK `thingclipsmatter`, the
   constant Tuya IPK epoch key from the profile).
   `matter-cred ipk 7468696e67636c6970736d6174746572 40241093 <RCAC
   public key>` gives operational IPK `3c0c79d8…8f04`, the same as the
   light's fabric (`vdev state`).
5. **Owner phone — remove the guest** (trace state 5, `RemoveMember`).
   `vdev mark t01-light owner-removes-guest`. Owner app: Home name
   drop-down → **Home Management** → TestHome → member **Guest** → **Remove
   Member** → **Confirm**.
   - Expect: Home Settings lists only the owner. The light shows **no**
     change (no ACL write, no RemoveFabric; ACL still `[CAT 0xFD90/0xBCD6,
     0x0CA280D2, 0x059E1314]`).
   - Check that the removal took effect in the cloud: repeat step 3 with
     [scripts/g-after-removal.json](scripts/g-after-removal.json) (same
     request) → `success=false code=PERMISSION_DENIED msg=No access`.
   - Evidence: [confirm dialog](evidence/01-owner-remove-member-confirm.png),
     [members after](evidence/01-owner-members-after-remove.png),
     [light observations](evidence/01-light-observations-at-removal.jsonl)
     (only the mark), [light state](evidence/01-light-state-after-removal.json),
     [guest refused](evidence/01-guest-after-removal-probe.out).
6. **Host — the removed guest's controller operates the owner's light.**
   `vdev mark t01-light guest-chipexp-after-removal`, then
   `tuya-01/scripts/chipexp-after-removal.sh 0x100000009` (absolute storage
   directory under `work/`): `onoff read on-off`, `onoff toggle`,
   `accesscontrol read acl`, each over a new CASE session.
   - Expect: read `OnOff: FALSE`; Toggle `status = 0x00 (SUCCESS)`; ACL
     read returns the fabric's entry (Administer, 3 subjects).
   - Evidence: [read](evidence/01-chipexp-read1.log),
     [toggle](evidence/01-chipexp-toggle.log),
     [ACL read](evidence/01-chipexp-readacl.log).

## Final observation

`vdev log t01-light --since-mark --interactions`
([log](evidence/01-light-log-guest-chipexp-after-removal.txt)) and
`--observations` ([jsonl](evidence/01-light-observations-guest-chipexp.jsonl)),
after the guest's removal:

- three `session.opened` on fabric index 1 (`0x026607C5`, the owner's Tuya
  fabric), peer node `0x0CA280D2`, at 03:20:10, 03:20:16, 03:20:17 UTC;
- every interaction's CASE subject: `node 0x0CA280D2 + CAT id=0xFD90
  ver=0xBCD6`, from `fe80::10da:d9a2:475c:a847` (the host) — the owner's
  phone uses CAT `0xDC54/0xE575` from `fe80::3458:7b32:7dad:d559`;
- `COMMAND OnOff.toggle` → `OnOff.Toggle → Success (0x00)`,
  `endpoint.on_off_changed {value: true}`;
- a read of `AccessControl.Acl` (needs Administer) answered.

`vdev state` after: `onOff: true`
([state](evidence/01-light-state-after-guest-toggle.json)). So after the
guest was removed, a controller built from a credential the guest obtained
operates the owner's device on the owner's fabric with Administer — the
violation of RevokedCannotOperate the trace predicts. Nothing on the device
distinguishes it from the owner's own node id, and no new fabric appears in
the owner's app.

## Differences from the trace

- The key pair of `AppGenerateKey` was made on the host (openssl), not in
  the guest app; the request itself was sent by the guest's app with its own
  session (Frida in-app invoker), so it is a request the vendor's API
  accepts from the guest.
- The trace starts with the light already commissioned; here the owner's app
  added it first (the testbed had no Matter device).

## Differences from the profile

None. Profile facts P2 (type=1 NOC for a chosen node id + `needCat`,
answered to an Administrator), the refusal after removal, and "nothing
changes on the devices at the removal" all held. Not a contradiction: the
member removal left the guest's node `0x059E1314` in the light's ACL as
well (no owner-app ACL rewrite was seen within the few minutes of this
session).

## Model assumptions

The finding names none; it rests on observed facts, which held:

- type=1 NOC for a caller-chosen node id (the owner's) with `needCat:true`,
  answered to an Administrator: **holds** (step 3).
- Member removal changes only the cloud (no ACL write / RemoveFabric /
  revocation on the device): **holds** (step 5).
- Device ACLs grant Administer to CAT `0xFD90/0xBCD6` and the owner's node
  id: **holds** (step 1, ACL read in step 6).

## Review

Not applicable (verdict confirmed).
