# Scenario: owner removes the guest (with a guest-added device and a guest-opened window), then re-shares

## Setup

Session 05, 2026-12-10 18:49–18:58 CST (UTC 00:49–00:58).

- TestHome: owner (emulator, uid `az1796938208220Rxxxx`, controller node
  `0x0CA280D2`), guest **Administrator** (Pixel, uid `az1772409059432Cxxxx`,
  controller node `0x059E1314`), home fabric `0x026607C5`.
- `light1` ("Light123", commissioned by the owner in 02): fabric index 1,
  node `0x100000001`, ACL `Administer/CASE [CAT 0xFD90/0xBCD6, 0x0CA280D2,
  0x059E1314]`, CASE sessions from both phones
  ([state](../evidence/05-light1-state-before.json)).
- `light2`: uncommissioned, restarted before the add
  ([state](../evidence/05-light2-state-before-add.json)).
- Channels: vdev log/state, logcat of both phones (`work/05-*-logcat.txt`,
  excerpts in `evidence/`), storage hashes, UI. No cloud traffic, no Frida
  (see journal).
- Storage before: [owner](../evidence/05-owner-storage-before.txt),
  [guest](../evidence/05-guest-storage-before.txt).

## Steps

1. Guest (Administrator): home `+` → **Add Device** menu (Add Device /
   Create Automation / Create Tap-to-Run / **Scan**) → Scan → Album → QR of
   light2 → "Uncertified Device" → **Add Anyway**; renamed **"GuestL2"**,
   Living Room ([success](../evidence/05-guest-add-success.png)).
2. Guest: light1 → settings → **Share via Matter Gateway** → "Safety Reminder"
   → Got It (window opened at 00:50:57 UTC,
   [screen](../evidence/05-guest-share-gateway-code.png)).
3. Owner, 30 s later: Home Management → TestHome → member "Guest" → **Remove
   Member** → "Are you sure you want to remove the member? After being
   removed, this member no longer has access to this home's devices and
   smart scenarios." → **Confirm** (00:51:28 UTC;
   [dialog](../evidence/05-owner-remove-member-confirm.png)).
4. Guest app (in foreground): dialog "You have been removed from the family
   TestHome" → Got It; app switched to the guest's own home GuestHome
   ([dialog](../evidence/05-guest-removed-dialog.png),
   [after](../evidence/05-guest-home-after-removed.png),
   [home list](../evidence/05-guest-home-list-after-removal.png)).
5. Guest app force-stopped and relaunched (00:51:51).
6. Owner app force-stopped and relaunched (00:52:07); opened light1 and its
   settings; opened GuestL2, toggled it **On**, opened its settings
   ([GuestL2 settings](../evidence/05-owner-guestl2-settings-after-removal.png)).
7. Owner: Home Settings → **Add Member** → App account, role
   **Administrator**, account of the guest → Save ("Waiting to join...").
8. Guest app: "Confirm Invitation" dialog → **Accept** (00:53:52;
   [dialog](../evidence/05-guest-invitation-dialog.png)).
9. Guest app force-stopped and relaunched twice (00:54:39, 00:56:19), opened
   Light123, pull-to-refresh on the home page (00:57:18).
10. Owner app restarted (01:00:02) and opened Light123 (01:00:51); guest app
    restarted a third time (01:01:13).
11. Owner: guest's Family Role → Common Member → Administrator (01:03, the
    intermediate state was not confirmed on screen), then guest app
    restarted a fourth time (01:03:19).

## Observed

### Guest adds a device (step 1)

- **Commissioner = guest phone**: PASE from the Pixel
  (`fd84:…:219e`), ArmFailSafe, SetRegulatoryConfig, attestation, CSRRequest,
  AddTrustedRootCertificate, **AddNOC with `caseAdminSubject = node
  0x059E1314` (the guest)** and IPK epoch key `thingclipsmatter`, from which
  the device itself creates the ACL entry `[Administer: node 0x059E1314]`
  (vdev: `source local (in-process, no network peer)`, as for the owner's
  adds; corrected in session 09: not a write by the phone); **CommissioningComplete
  over CASE from the guest's node `0x059E1314` + CAT `0xDC54/0xE575`**; then
  UpdateFabricLabel "Tuya" and a CASE ACL write by the guest:
  `Administer/CASE [CAT 0xFD90/0xBCD6, node 0x059E1314, node 0x0CA280D2]`
  ([log](../evidence/05-light2-log-guest-add.txt)).
- Device NOC: node **`0x100000005`**, fabric `0x026607C5`, issuer RCAC
  `0xCACACACA00000001`, no ICAC, validity 2026-12-11 → 2046-12-06
  ([decoded](../evidence/05-light2-noc-decoded.txt),
  [state](../evidence/05-light2-state-after-guest-add.json)). Operational IPK
  `3c0c79d8…` = the same as light1's (same epoch key, fabric, root).
- The **owner phone opened a CASE session to the new device 3 s after
  CommissioningComplete** (00:49:47), without any action on the owner phone.
- Same flow as the owner's adds (02, 04) except the identity: the ACL
  subjects list puts the **commissioning phone's node first** (owner adds:
  `[CAT, 0x0CA280D2, 0x059E1314]`; guest add: `[CAT, 0x059E1314,
  0x0CA280D2]`).

### Window opened by the guest (step 2)

- `AdministratorCommissioning.OpenCommissioningWindow` from the guest's node
  `0x059E1314` over CASE, discriminator 4036, timeout 300 s, iterations
  1000 (enhanced window, adminFabricIndex 1, vendor 0x125D)
  ([log](../evidence/05-light1-log-guest-open-window.txt)). No revoke first
  (no window was open).

### Removal (steps 3–6)

- **Device side: nothing at all.** From the removal mark through the guest's
  and the owner's app restarts and the owner opening both devices, neither
  device received an ACL write, RemoveFabric, RevokeCommissioning or any
  fabric change; the only events are new CASE sessions from the **owner**,
  subscriptions, and the owner's `OnOff.On` on GuestL2
  ([light1 obs](../evidence/05-light1-observations-after-removal.jsonl),
  [light2 obs](../evidence/05-light2-observations-after-removal.jsonl),
  [light1 log](../evidence/05-light1-log-after-guest-removal.txt),
  [light2 log](../evidence/05-light2-log-after-guest-removal.txt)).
- Both ACLs still name the guest's node `0x059E1314` with Administer
  ([light1](../evidence/05-light1-state-after-removal-events.json),
  [light2](../evidence/05-light2-state-after-removal-events.json)). On
  light2, the guest-commissioned device, the guest also remains the
  `caseAdminSubject` of the fabric's first ACL write and the device's NOC is
  unchanged.
- **The window the guest opened stayed open** through the removal and all
  the events above: `EnhancedWindowOpen` at 00:51:30 and 00:52:38; it closed
  at **00:55:57.8**, 300 s after it opened (00:50:57.8), i.e. by its own
  timeout.
- The guest's pre-removal CASE sessions were not closed by the device; their
  subscriptions ended at 00:55:54–57 (the guest's app had been killed at
  00:51:51).
- **Guest phone after removal** (step 5): the controller loaded **both**
  fabrics from its CHIP KVS — index 1 (own home `0x01E1B4B3`, node
  `0x10000`) and **index 2 (`0x026607C5`, node `0x059E1314`)** — and
  started on index 1 only ("Joined the fabric at index 1"); no Sigma1 reached
  light1 or light2
  ([CHIP log](../evidence/05-guest-logcat-restart-after-removal-thing-matter.txt)).
  The removed home's fabric entry (NOC, RCAC, keys under `f/2/*`) stays in
  the guest's KVS.
- **Owner phone** after its restart: new CASE sessions (node `0x0CA280D2`)
  to both devices, two subscriptions each; controls GuestL2 (a device the
  removed guest commissioned) over its own session.
- **Apps**: the owner's member list shows only the owner right away
  ([screenshot](../evidence/05-owner-members-after-remove.png)); GuestL2
  stays in the owner's home with full settings (Share Device, Share via
  Matter Gateway, Matter Service, Remove Device). The guest's home list
  holds only GuestHome.
- **Storage** (removal → after events): on both phones only the encrypted
  Matter MMKV files (`MatterKeyValueStorageManager<uid>`,
  `thing_matter_kv<uid>`) and generic files changed; nothing was added or
  deleted ([diff](../evidence/05-storage-diff-removal.txt)). Contents not
  readable (MMKV encrypted).

### Re-share (steps 7–9)

- The invitation reached the guest app at once (system notification "Home
  Message" and an in-app "Confirm Invitation" dialog); accepting it made the
  guest Administrator again ([owner](../evidence/05-owner-members-after-reshare.png)).
- **Same controller identity**: at each start after re-joining, the guest's
  controller started on fabric index 2 (`0x026607C5`) with the **same node
  id `0x059E1314`** as before the removal ("Joined the fabric at index 2")
  ([fabric lines](../evidence/05-guest-logcat-fabric-lines.txt)). Whether the
  NOC bytes were re-issued is not visible.
- **No device-side change** at the re-share either (no ACL write; the guest's
  node was never removed from the ACLs).
- **The re-joined guest's app did not connect**: after acceptance, two app
  restarts, opening Light123 and a pull-to-refresh (00:53:52–00:58), no CASE
  attempt (no Sigma1) reached light1 or light2, and the guest app showed both
  **Offline** ("Device Offline" on the panel)
  ([home](../evidence/05-guest-after-accept-offline.png),
  [panel](../evidence/05-guest-light1-offline-after-rejoin.png),
  [light1 log](../evidence/05-light1-log-reshare-and-guest-restarts.txt),
  [light2 log](../evidence/05-light2-log-reshare-and-guest-restarts.txt)).
  Before the removal every guest app restart opened CASE at once (03, 04).
  Steps 10 and 11 changed nothing: the owner's restart opened CASE from the owner
  only, no phone wrote an ACL, and the guest's third restart again sent no
  Sigma1. The only Sigma1 messages either device received after the removal
  came from the owner's restarts (00:52:09, 01:00:12)
  ([Sigma1 list](../evidence/05-sigma1-after-removal.txt)).
- **Code** ([note](../evidence/05-code-matter-connect-gate.md)): the app
  connects only to devices for which the cloud's
  `smartlife.m.matter.device.node.batch.get` returns `control = true` on the
  current home fabric (`com.thingclips.sdk.matter.presenter.pdqppqb`, the
  `DeviceNodeBean` gate); otherwise it logs "Device does not have access" and,
  if the device is cloud-online, asks for an ACL sync over MQTT
  (`notifyAccessControlList`). Role is not checked on this path. **Inferred**:
  after the re-join the cloud reports `control = false` for the guest on both
  devices (**observed** in session 07, see the addendum below), although
  both devices' ACLs then still granted the guest's node Administer; no event tried here (owner restart, owner opening the device)
  made a phone rewrite the ACL or the cloud flip the flag.
- Storage after re-share: again only the encrypted Matter MMKV files changed
  on the guest phone.

### Session 06: further attempts to get the re-joined guest connected (01:05–01:08 UTC)

Marks `06-guest-reconnect` on light1 and light2. Storage snapshots before and
after: `evidence/06-{owner,guest}-storage-{before,after}.txt`;
[diff](../evidence/06-storage-diff.txt).

1. Guest app (left running since 05) still shows both devices "Offline".
   Tapping Light123 shows the card hint **"This shared device cannot be
   connected over Matter and can be used only after the sharer connect to it
   over the LAN."** ([screenshot](../evidence/06-guest-light1-tap-toast.png))
   (**observed**). In the code this text appears only when
   `device.node.batch.get` returned `control=false` for the device and
   `acl.sync.list` returned `overLimit=false`
   ([note](../evidence/06-code-acl-sync-status-hint.md)) (**code**). So the
   cloud's `control=false` for the re-joined guest is now **inferred from
   the UI and code together**, not just from the missing Sigma1.
2. Owner opened Light123 → settings → **Matter Service** (01:07). On light1
   the owner's existing CASE session (node `0x0CA280D2`, CAT `0xDC54/0xE575`)
   only **read** `OperationalCredentials.Fabrics`, `BasicInformation.VendorId`
   and `ProductId`. There was no write, invoke or ACL change on light1, and
   light2 saw one read only
   ([light1 log](../evidence/06-light1-log-reconnect-events.txt),
   [light2 log](../evidence/06-light2-log-reconnect-events.txt)) (**observed**).
   The owner's storage did not change at all ([diff](../evidence/06-storage-diff.txt)).
3. Guest app force-stopped and launched (01:07:41). Its CHIP controller
   loaded fabric index 1 (`0x01E1B4B3`, node `0x10000`) and index 2
   (`0x026607C5`, node `0x059E1314`), updated index 2 and **joined the
   controller on index 2, the TestHome fabric**
   ([log](../evidence/06-guest-logcat-restart-thing-matter.txt)). After the
   05 removal it had started on index 1. Still **no Sigma1** from the guest
   to either device (raw `vdev log` since the mark), and both devices stay
   "Offline" in the guest app (**observed**). Only the guest's two Matter MMKV
   files were rewritten, as at every app start.

So after the removal and re-share the guest's phone holds and loads the
home fabric's controller identity, and both device ACLs grant that node
Administer. The cloud's per-device `control` flag alone keeps the guest
app from opening CASE. No phone-side event tried (05: four guest restarts,
a refresh, owner restarts and panel opens, a role round trip; 06: owner
Matter Service, a guest restart) changed the flag. The owner's AclWriter
wrote nothing, so the cloud does not report these devices as needing an
ACL sync to the owner (**inferred**, see
[cloud-api.md](../cloud-api.md#thingmmatterdeviceaclsynclist-v10-acl-sync-status)).

## State after

- light1: unchanged from before the scenario (fabric, NOC, ACL with owner and
  guest nodes); window closed (timeout); sessions from the owner.
- light2 = **GuestL2** in TestHome: fabric index 1 `0x026607C5`, node
  `0x100000005`, ACL `[CAT 0xFD90/0xBCD6, 0x059E1314, 0x0CA280D2]`,
  `caseAdminSubject` was the guest; owner sessions.
- Guest: Administrator of TestHome again, same node id; its app shows the
  devices offline (open question).
- Unchanged throughout: RCAC `0xCACACACA00000001`, IPK epoch key, fabric id,
  owner's and guest's node ids, both devices' ACLs.

## Findings

1. **An Administrator guest commissions with its own identity**
   (**observed**): the guest phone is the commissioner, `caseAdminSubject` =
   the guest's node `0x059E1314`, it sends CommissioningComplete over its own
   CASE session and writes the same cloud-style ACL (home CAT + all members'
   node ids, own node first). The device NOC comes from the same RCAC with the
   next node id in the home's sequence (`0x100000005` after `…04`), so node
   ids are allocated per home/fabric, not per commissioner
   (**inferred** from the sequence 1, 2, 3, 4, 5 across owner and guest adds).
2. **Removing a member changes nothing on the devices** (**observed**): no
   ACL write, RemoveFabric or window revocation, right after the removal and
   after app restarts of both phones and the owner opening/controlling both
   devices. The removed guest's node id keeps Administer on every device,
   including the one it commissioned (where it was `caseAdminSubject`).
   Matches the code reading that member APIs trigger no Matter operation
   ([cloud-api.md](../cloud-api.md#endpoints-home-sharing)).
3. **A commissioning window the guest opened stays open after its removal**
   and closes only by its 300 s timeout (**observed**).
4. **The removed guest's phone keeps the home fabric in its CHIP KVS** (NOC
   chain, node `0x059E1314`) and loads it at every app start, but its app
   does not start a controller on it or connect while it is not a member
   (**observed**, CHIP log + no Sigma1).
5. **Re-sharing gives the guest the same controller identity** (same node id
   on the same fabric) and changes nothing on the devices (**observed**).
6. After re-joining, the guest's app did not reconnect to the home's devices
   within the session (**observed**; cause open).

## Open questions

- Cloud side (unobserved): whether the removal revokes or blacklists the
  guest's NOC / node id in the cloud (`acl.sync` list), and whether the
  cloud would still answer `noc.issue type=2` / `derivation.passcode.get`
  for the removed guest (boundary candidates).
- Why the re-joined guest's app does not connect. Hypotheses: (a) cloud
  `node.batch.get` returns `control=false` for the guest until an ACL
  write/report happens (check: response of `node.batch.get` — needs traffic
  or Frida; or an event that makes the owner phone run `acl.sync` /
  `writeAccessControlList`, e.g. a role change or re-adding a device);
  (b) a stale per-device cache `DEVICE_NODE_<devId>` / FabricInfo in the
  guest's MMKV (check: only after decrypting MMKV). Release logs carry none
  of the code's log strings.
- Whether the guest's NOC was re-issued on re-join (same node id either way).

## Session 07 addendum (boundary-explore observation)

At 01:16:58 and 01:20:47 UTC on 2026-12-11 the **owner's app** (home load
after restarts) rewrote both devices' ACLs to `[CAT 0xFD90/0xBCD6, owner
0x0CA280D2]`, dropping the re-joined guest's node `0x059E1314`, after the
cloud's `acl.sync` list stopped including the guest and `acl.sync.list`
answered `syncStatus:0`. So the device side of a removal + re-join is
eventually changed by the **owner's** phone, driven by the cloud list, not
at the moment of the removal. Details and the inferred trigger:
[boundary.md](../boundary.md#side-observation-the-owners-app-removed-the-re-joined-guest-from-both-device-acls-01160120-utc).

## Session 07 addendum (cloud side of a removal)

A second removal (01:30:50 in 07, request `smartlife.m.group.member.remove`
v3.0 `{id:318294433}`) was watched in the cloud (**observed**,
[boundary.md](../boundary.md#p1p6-after-removal-guest-removed-app-still-signed-in)):
the removed account at once gets `PERMISSION_DENIED` for every Matter API
tried (`node.batch.get`, `noc.issue` type 1 and 2, passcode, `acl.sync`,
shared-device NOC) and `1106` for `device.auth`; the owner's `acl.sync`
no longer lists its node. The phones still sent nothing to the devices; at
that moment both device ACLs had already lost the guest node through the
owner's 01:16/01:20 writes, so whether a removal alone later leads the
owner's app to rewrite the ACL is not separable from 07's sequence. The
second re-join went by invitation code (accept of the account invitation
was refused, `PERMISSION_DENIED`) and kept member id 318294433 and node
`0x059E1314`; the guest stayed `control:false` and absent from `acl.sync`
through session 08.
