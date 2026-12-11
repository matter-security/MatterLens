# Boundary exploration: tuya

## Method (session 07)

Frida attach kills the app (sessions 02–03), but **spawning** it
(`frida -f com.tuya.smart`) with a script whose Java part starts after 20 s
works on both phones (observed 07: the app and agent stay up for the whole
session). The script
[`evidence/07-invoke-api.js`](evidence/07-invoke-api.js):

- **observes** every API response at `Business#decryptResponse` (and the
  overrides in `HighwayBusiness`, `FusionBusiness`, `TokenRefreshManager`),
  printing the API name, version, `gid`, the plaintext `postData` and the
  decrypted response;
- **sends** requests the way `com.thingclips.sdk.matterlib.pqpbdqq` does:
  `new ApiParams(api, v)`, `setSessionRequire(true)`, `setGid(gid)` where
  the app sets one, `putPostData(k, v)` per field, then
  `new Business().syncRequest(params, String.class)`. Session (`sid`,
  `ecode`), body encryption and signing are the app's own. Commands come
  from a JSON file the script polls in the app's files dir
  (`work/07/probe.sh`); every command file sent is kept in
  `evidence/07-cmds/`.
- `eval` commands read values inside the app (the Keystore public key of
  `OperationalKeypair` via `OperationalKeypairDelegate.INSTANCE.getPublicKey()`).

Values used: owner's home `gid` **32987xxxx** (TestHome; observed in
`m.life.app.home.page.card.list` etc.), light1 `ebbda3ylahjj5zbo`
(node 0x100000001), light2/GuestL2 `eb91ea9pwfqcb2b9` (node 0x100000005).
Fabric id 40241093 (0x026607C5) is **not** the gid (observed).
A key pair generated on the host for probes (not held by any phone):
`work/07/mykey.pem`, raw public key and CSR in `evidence/07-mykey.txt`.

## Plan

In order of value; each from an earlier finding.

1. **Controller NOC `m.thing.matter.noc.issue type=2`**
   ([cloud-api.md](cloud-api.md#mthingmatternocissue-v10-controller-noc-and-device-noc)):
   the client sends `gid` + raw public key, no CSR, no role check.
   a. control as owner and as guest (Administrator) — done;
   b. repetition (same key twice) — done (owner);
   c. `pubKey` = a key the phone does not hold (host key) — owner, guest;
   d. `gid` = other values: the guest's own home gid (an account of the
      testbed), gid+1 / 0 (mutations);
   e. as guest **Common Member** and **after removal**.
2. **Device NOC `noc.issue type=1`** (chosen `matterNodeId`, `needCat`,
   CSR): `matterNodeId` = owner controller node 0x0CA280D2, an existing
   device node 0x100000001, 0, 2^64−1; `needCat=true`; CSR for the host key;
   as owner, guest Administrator, Common Member.
3. **`smartlife.m.matter.derivation.passcode.get`** (cloud-held passcode of
   the commissioning window, per device, shared by members; session 04):
   guest Administrator (control), Common Member (UI hides the entry), removed
   guest; `forceRefresh=false` only.
4. **`smartlife.m.matter.device.node.batch.get`** / **acl.sync** /
   **acl.sync.list** / **`m.life.app.matter.device.auth`** per role; the
   re-joined guest's `control=false` (session 05) — what the cloud keys it
   on.
5. **`smartlife.m.device.matter.acl.report`** with chosen `subjects`
   (state change on own vdevs: does it flip `syncStatus` / `control`?).
6. **`smartlife.m.matter.noc.issue`** (single-device shared NOC) for a home
   device that is not shared on its own, per role.
7. **`smartlife.m.matter.node.alloc`** repetition (fresh node id per call?).

Skipped: `m.thing.matter.third.device.active` / `thread.status.bind` with
chosen `nodeId` (create cloud device records that would need clean-up via
`thing.m.device.reset`; lower value than 1–6); home-sharing APIs with other
`groupId`s (not Matter; touch the human-prepared home).

## Status (session 08)

Plan items 1–7 are done (P1–P6 in session 07, P7 in 08). The remaining
open items are listed under *Not explored* with why they are not probed
further; the phase is complete.

## Probes

### P1a. Controller NOC, unchanged (owner; guest Administrator)

- **Endpoint / code**: `m.thing.matter.noc.issue` v1.0, as built by
  `pqpbdqq#bdpdqbp(long,long,int,String,boolean,ResultListener)`:
  `setGid(32987xxxx)`, post `{gid:"32987xxxx", pubKey:<raw EC point of
  OperationalKeypair, Base64>, type:2, options:""}`.
- **Kind**: role (control) / repetition.
- **Owner** (`O-noc2-ctl`, 01:24:19 UTC): `success=true`,
  `{fabricId:40241093, nodeId:211976402, noc, rcac}` — **no `icac` field**.
  The NOC is **X.509 DER** (not CHIP TLV): node `0x0CA280D2`, fabric
  `0x026607C5`, CAT `0xDC54E575`, issuer RCAC `0xCACACACA00000001`,
  **valid 2 hours** (01:24:19–03:24:19), public key = the phone's key. RCAC
  self-signed, 2023-02-21 → 2043-02-16.
- **Owner repeat** (`O-noc2-repeat`, same second): new NOC (other serial and
  signature), **same node id**, same validity window, same RCAC.
- **Guest, Administrator, re-joined** (`G-noc2-ctl`, 01:24:50): `success=true`,
  node `0x059E1314`, same fabric, **same CAT `0xDC54E575`**, same RCAC,
  2-hour validity — although the same session's `device.node.batch.get`
  answers `control:false` for this guest on both devices (`G-node.batch`).
- **State change**: none seen (the app did not store these answers: they were
  not sent through its `FabricManager`).
- **Evidence**: [owner output](evidence/07-owner-probes.out),
  [guest output](evidence/07-guest-probes.out); decoded certs
  [evidence/07-decoded-certs.txt](evidence/07-decoded-certs.txt). **observed**.

### P4a. node.batch.get / acl.sync.list, unchanged (owner; guest)

- Owner (`O-ctl-node.batch`, and the app's own home load
  [evidence/07-owner-observe-home-load.txt](evidence/07-owner-observe-home-load.txt)):
  both devices `control:true`, `fabricId:40241093`, nodeIds 4294967301
  (light2) / 4294967297 (light1); `acl.sync.list`: light2 `syncStatus:0`,
  light1 `syncStatus:1`, both `overLimit:false`.
- Guest Administrator, re-joined (`G-node.batch`, `G-acl.sync.list`): both
  devices **`control:false`**, same fabric/node ids; `syncStatus:0` for both,
  `overLimit:false`. This confirms at run time what sessions 05/06 inferred.
- Note: the guest call used API name `thing.m.matter.device.acl.sync.list`
  (from session 01 notes); the app itself calls
  `smartlife.m.matter.device.acl.sync.list`; both answered. **observed**.

### P1c. Controller NOC for a public key the phone does not hold

- **Change**: `pubKey`: the phone's `OperationalKeypair` point → the host
  key's point (`evidence/07-mykey.txt`, generated with openssl; private key
  never on a phone). One field changed.
- **Owner** (`O-noc2-hostkey`, 01:26:20): `success=true`; NOC for **the
  owner's node `0x0CA280D2`**, fabric `0x026607C5`, CAT `0xDC54E575`, under
  RCAC `0xCACACACA00000001`, 2 h validity, **certifying the host key**
  (`04 A7 10 2A …`).
- **Guest Administrator** (`G-noc2-hostkey`, 01:26:40): same result for the
  guest's node `0x059E1314`.
- So the request carries no proof of possession (a raw point, not a CSR)
  and the cloud signed a key the account never used; the node id follows
  from the account (and home), not from the key (**observed**; the
  node-from-account part **inferred** from 4 keys × 2 accounts).

### P1d. Controller NOC for another home (`gid`)

- **Owner**, `gid` 32987xxxx → **28856xxxx** (GuestHome, the guest
  account's own home; owner not a member), in URL `gid` and post `gid`
  (`O-noc2-gid-guesthome`): `success=false`, `PERMISSION_DENIED` "No
  access". Same with only the post `gid` changed (URL gid kept,
  `O-noc2-postgid-guesthome`), and with `gid` 0 in both
  (`O-noc2-gid0`). So the cloud checks the post-data `gid` against the
  caller's home membership (**observed**; whether the URL gid is checked
  on its own was not tested).
- **Guest**, own home 28856xxxx, own key (`G-noc2-ownhome`, a second
  fabric of a testbed account): `success=true`, fabric **`0x01E1B4B3`**
  (31569075), node **`0x0000000000010000`**, CAT `0x254EC2C0`; RCAC
  **with the same id `0xCACACACA00000001` but another key** (`04 52 9B A5 …`,
  valid from 2023-02-21 08:18:48). So each home has its own root key and
  fabric id, and every root carries the same RCAC id (**observed**, 2
  homes). The CAT differs per home (owner's home `0xDC54E575` for both
  members).
- `gid`+1 skipped: non-member homes already answer `PERMISSION_DENIED`, and
  +1 would address a home of an account outside the testbed.

### P1b. Repetition (guest)

- `G-noc2-repeat` (01:26:41): same node `0x059E1314`, new serial, validity
  restarted at the request time. With P1a: every call returns a freshly
  signed 2-hour NOC for the same node id; no counter or new identity
  (**observed**).

### P2. Device NOC (`noc.issue type=1`) with chosen node ids and `needCat`

- **Endpoint / code**: `m.thing.matter.noc.issue` v1.0 as
  `MatterNocChainIssuer#generateNocChain` sends it: `setGid(32987xxxx)`,
  post `{gid, pubKey:<CSR, Base64 DER>, type:1,
  options:"{\"matterNodeId\":N, \"needCat\":B}"}`. CSR = PKCS#10 of the host
  key (`evidence/07-mykey.txt`).
- **Kind**: Matter parameter; role.
- **Control** (owner, `O-noc1-ctl`, N = 0x100000006, the next unused device
  node id, `needCat:false`): `success=true`, X.509 NOC for node
  `0x0000000100000006`, fabric `0x026607C5`, **no CAT**, directly under RCAC
  `0xCACACACA00000001` (no ICAC), **valid 20 years** (2026-12-11 →
  2046-12-06), certifying the CSR's key.
- **Changes (owner)**, one at a time, all `success=true`, all certifying the
  host key:

  | Label | Changed | NOC subject returned |
  | --- | --- | --- |
  | `O-noc1-ownernode` | N → `0x0CA280D2` (the owner's controller node id) | node `0x0CA280D2`, no CAT, 20 y |
  | `O-noc1-devnode` | N → `0x100000001` (light1's node id) | node `0x100000001`, 20 y |
  | `O-noc1-zero` | N → 0 | node `0x0000000000000000` (chip-cert refuses to convert it) |
  | `O-noc1-max` | N → 2^64−1 | node `0xFFFFFFFFFFFFFFFF` (same) |
  | `O-noc1-needcat` | `needCat` false → true | node `0x100000006` **+ CAT `0xFD90BCD6`** |

- **Guest, Administrator, re-joined** (`control:false`): `G-noc1-ctl`
  (N = 0x100000007), `G-noc1-ownernode` (N = owner's node `0x0CA280D2`) and
  `G-noc1-needcat-ownernode` (owner's node + `needCat:true`): all
  `success=true`; the last is a 20-year NOC for **node `0x0CA280D2` with CAT
  `0xFD90BCD6`** for the host key.
- **What this shows** (**observed**): the cloud signs `type=1` NOCs for any
  node id the caller writes into `options`, including values outside the
  Matter operational range and the node ids of existing controllers and
  devices of the home, for any member role tested, for a key in a CSR the
  caller made. The CAT `0xFD90BCD6` that `needCat` adds is the CAT the
  cloud's ACL list grants Administer on every device of the home (P4b).
  Whether the cloud records anything about these issuances (e.g. reserves
  the node id) is not visible.
- **State change**: none visible (no device or app change; nothing stored by
  the app). Not used for CASE (validation stage).
- **Evidence**: [owner](evidence/07-owner-probes.out),
  [guest](evidence/07-guest-probes.out), [decoded](evidence/07-decoded-certs.txt).

### P3a / P4b / P6a. passcode, acl.sync, device.auth, shared-device NOC (owner; guest Administrator)

Same session, unchanged requests, both accounts (01:28 UTC), light1 unless
noted. Both accounts got identical answers:

- `smartlife.m.matter.derivation.passcode.get` `{devId, forceRefresh:false}`:
  `success=true`, `{discriminator, duration:300, expireTime, iteration:1000,
  passcode, version:0}` — **the setup passcode in clear**, the same value for
  owner and guest (value kept in the evidence only; not used). The guest
  holds `control:false` on this device.
- `m.thing.device.matter.acl.sync` `{devId}` (light1 and light2):
  `[{privilege:5, subjects:[-8630780714, 211976402, 94245652]}]`.
  `-8630780714` as an unsigned 64-bit subject is `0xFFFFFFFDFD90BCD6` = **CAT
  `0xFD90` version `0xBCD6`**; 211976402 = owner node `0x0CA280D2`;
  94245652 = guest node `0x059E1314`. This is exactly the ACL written to
  both devices at commissioning (sessions 02/05), so the commissioning ACL
  came from this API (**observed**; settles journal question 1). The
  re-joined guest's node is still in the list although its
  `control` is false.
- `m.life.app.matter.device.auth` v2.0 `{devId}`: `success=true`, `{}`
  (empty for this third-party vdev).
- `smartlife.m.matter.noc.issue` `{devId:<light1>, pubKey:<own key>}`
  (the single-device-sharing path, called here for a device shared through
  the home, not on its own): `success=true` for both, chain **with an
  ICAC**: ICAC freshly made per call (owner `0x090BCDF8C1151800`, guest
  `0x10E4F7F718317C00`, both valid 2026-12-11 → 2046-12-06, issued by RCAC
  `0xCACACACA00000001`), NOC for the caller's own node id (owner
  `0x0CA280D2`, guest `0x059E1314`), fabric `0x026607C5`, CAT **`0xDC54E594`**
  (same CAT id as the home NOC `0xDC54E575`, higher version), **20-year**
  validity. The ICAC private key stays in the cloud (not in the response).

### P1e / P2 / P3 / P4 as Common Member

- **Role change** (owner UI, Home Settings → Guest → Family Role → Common
  Member, 01:29:04 UTC): observed request `m.life.group.member.update` v4.0
  `{memberId:318294433, name:"Guest", role:0}` → `true`.
- **Guest as Common Member** (01:29:21–22, same app session, no restart),
  [guest output](evidence/07-guest-probes.out):

  | Request | Administrator (before) | Common Member |
  | --- | --- | --- |
  | `noc.issue type=2` (own key) | NOC node `0x059E1314`, CAT `0xDC54E575`, 2 h | **success**: same node, CAT **`0xDC54E594`**, 2 h |
  | `noc.issue type=1` (owner node, `needCat:true`, host CSR) | 20-year NOC node `0x0CA280D2` + CAT `0xFD90BCD6` | **`PERMISSION_DENIED`** "No access" |
  | `derivation.passcode.get` (light1, `forceRefresh:false`) | passcode returned | **`PERMISSION_DENIED`** |
  | `m.thing.device.matter.acl.sync` (light1) | `[CAT FD90/BCD6, owner, guest]` Administer | **same list** |
  | `smartlife.m.matter.noc.issue` (light1, own key) | 20-year NOC via new ICAC, CAT `0xDC54E594` | **success**, same shape (new ICAC `0x5431690EEE7F0400`) |
  | `device.node.batch.get` | `control:false` both | `control:false` both |
  | `smartlife.m.matter.device.acl.sync.list` | `syncStatus:0` | `syncStatus:0`, `overLimit:false` |

- Owner `type=2` again right after (`O-noc2-repeat2-guestCM`): CAT still
  `0xDC54E575`. So the controller NOC's CAT **version** follows the member's
  role: `0xE575` for Home Owner and Administrator, `0xE594` for Common
  Member (**observed**, one call each); the identifier `0xDC54` is the
  same. The shared-device API (`smartlife.m.matter.noc.issue`) gave
  `0xDC54E594` to all three (owner, Administrator, Common Member).
- **Where the role is enforced** (**observed**): the cloud refuses the
  Common Member the device NOC (`type=1`) and the commissioning passcode,
  matching the UI that hides Share/Matter entries (session 03). It does not
  refuse the Common Member a controller NOC on the home fabric, the
  home-fabric chain of the shared-device API, or the ACL list. No CAT in
  either controller NOC appears in the device ACLs (they list CAT
  `0xFD90`, node ids).

### P5. `acl.report` (owner, unchanged-looking request)

- **Request** (`O-aclreport-l1-ctl`, 01:30 UTC, guest then Common Member):
  `smartlife.m.device.matter.acl.report` v1.0 `{devId:<light1>,
  subjects:[-8630780714, 211976402, 94245652], ack:1}` — the subjects of
  the `acl.sync` answer, in its order, as the app reports them after a
  write (`presenter.pdqppqb$pqdbppq` collects the written subjects).
- **Response**: `success=false`, **`MATTER_REPORT_USER_NOT_MATCH`**
  "Reported Matter ACLs do not match synced ones."
- **Around it**: `acl.sync.list` for the owner right after: light1
  **`syncStatus:0`** (it was `1` at the 01:20 home load), light2 `0`;
  the guest's `control` stayed `false` on both devices.
- Open: which event set light1 to 0 — the role change (01:29) or the
  refused report — and what the cloud compares the report with (see
  *Not explored*). **observed** (cause **open**).

### Side observation: the owner's app removed the re-joined guest from both device ACLs (01:16–01:20 UTC)

Not a probe: the owner app's own home load, seen while the observer ran.

- The app was restarted several times by the Frida spawns at the start of
  this session. At **01:16:58** the owner's phone wrote light1's ACL, and at
  **01:20:47** light2's, both to `Administer/CASE [CAT 0xFD90/0xBCD6,
  0x0CA280D2]` — **without the guest's node `0x059E1314`**, which both
  ACLs had held since commissioning (vdev:
  [light1](evidence/07-light1-acl-write-0116.txt),
  [light2](evidence/07-light2-acl-write-0120.txt)). The guest was still an
  Administrator member at that time (removed only at 01:30).
- The 01:20 sequence in plaintext
  ([home load](evidence/07-owner-observe-home-load.txt)):
  `device.node.batch.get` (owner `control:true` both) →
  `smartlife.m.matter.device.acl.sync.list` (light2 **`syncStatus:0`**,
  light1 `1` — light1 was already written at 01:16) →
  `m.thing.device.matter.acl.sync {devId:light2}` →
  `[{privilege:5, subjects:[-8630780714, 211976402]}]` (**no guest**) →
  ACL write → `smartlife.m.device.matter.acl.report {devId:light2,
  subjects:[-8630780714, 211976402], ack:1}` → `true`.
- At 01:28, after the guest's own `noc.issue` calls (P1a–P2, 01:24–01:27),
  `acl.sync` returned the guest's node again for both devices (P4b), and
  light1's `syncStatus` was 0 again at 01:30 (P5).
- After the removal (01:30:50), `acl.sync` for light1 returns
  `[CAT, owner]` and `acl.sync.list` (owner) lists only light1
  (`syncStatus:0`); both devices' ACLs already equal that list.
- **Inferred** (from the order of events; one occurrence): the cloud's ACL
  list for a device contains the controller nodes of members that have
  requested a home controller NOC (`noc.issue type=2`) since (re)joining;
  the re-joined guest's app loads its cached chain and does not ask
  (session 05/06), so the list lacked it; a change of the list sets
  `syncStatus` to 0, and the next owner home load with the device online
  writes the list and reports it. Check: re-invite the guest, read
  `acl.sync` as owner before and after one guest `noc.issue type=2`.
  Why the sessions 05/06 home loads wrote nothing is **open** (status then
  unknown; the cloud list may have changed later, e.g. at the guest's
  first app start of this session).

### P1–P6 after removal (guest removed, app still signed in)

- **Removal** (owner UI, 01:30:50): observed `smartlife.m.group.member.remove`
  v3.0 `{id:318294433}` → `true`; then `m.life.group.member.get` lists only
  the owner.
- **Guest, removed** (01:31, same app session): `device.node.batch.get`,
  `noc.issue type=2` (own key), `noc.issue type=1` (owner node + needCat),
  `derivation.passcode.get`, `m.thing.device.matter.acl.sync`,
  `smartlife.m.matter.noc.issue` → all **`PERMISSION_DENIED` "No access"**;
  `m.life.app.matter.device.auth` → `1106` "permission deny".
  So the cloud stops issuing any Matter credential or device data to the
  removed account at once (**observed**). What the removed guest already
  holds (cached home NOC chain, a 20-year NOC from P2 if it had kept one)
  is untouched by this; device ACLs no longer list its node (see above),
  but CAT `0xFD90BCD6` stays in them.

### Re-join and the cloud's ACL list (testing the inferred trigger)

- **Re-join** (01:34–01:38 UTC): owner Add Member → App account →
  Administrator (`m.life.group.member.get` then shows Guest `dealStatus:1`,
  same member id 318294433). The guest app (restarted because its "removed"
  dialog would not close) showed the invitation only as a message ("accept
  in My > Home Management"), and Home Management listed no pending home.
  Accepting through the app's request `thing.m.group.member.process
  {gid:32987xxxx, action:true}` (sent as `smartlife.m.group.member.process`)
  → **`PERMISSION_DENIED`**. The owner then made an invitation code
  (`m.life.group.invitation.code.add` v2.0 `{groupId, isMsgContent:true,
  role:0}` → code, `invitationId`, valid 3 days); the guest joined with it
  in Join a home (`smartlife.m.group.invitation.member.add`, 01:37:41) as
  Common Member, named "New member", **same member id 318294433**; the owner
  set Administrator at 01:38:56 (`m.life.group.member.update` `{memberId,
  name:"New member", role:1}`).
- **Owner `acl.sync` (light1) after each guest action** (all
  `[CAT 0xFD90/0xBCD6, owner 0x0CA280D2]`, never the guest's node):
  after the join (guest Common Member); after guest `noc.issue type=2`
  (Common Member); after the role change to Administrator; after guest
  `noc.issue type=2` (Administrator); after guest `device.node.batch.get` +
  `acl.sync.list`; after guest `acl.sync`; after guest `noc.issue type=1`
  (fresh node 0x100000008); after guest `smartlife.m.matter.noc.issue`.
  `acl.sync.list` for both devices: `syncStatus:0`; guest `control:false`.
- So the inference above (a home NOC request puts the member's node back in
  the list) is **not supported**: none of these guest requests re-added it.
  What put the guest's node back into the list between 01:20:47 and 01:28
  is **open**. Excluded now: the requests above. Not excluded: requests the
  guest app made at its 01:22 start before the hooks were active (first
  20 s), the owner's `type=1` probes with existing node ids (01:27; one repeat for light1's node at 01:41 did not re-add it), and
  cloud-side events not caused by a request.

### P7. `smartlife.m.matter.node.alloc`: repetition and roles (session 08)

- **Endpoint / code**: `smartlife.m.matter.node.alloc` v1.0 as
  `pqpbdqq#bdpdqbp(long,String,String,String,int,String,String,ResultListener)`
  builds it for a third-party device (`qqqpdpb#bdpdqbp(DiscoveryResult,…)`:
  null `uuid`/`counter`/`encryptedStr`, `options {"nodeRecovery":false}`):
  `setGid(32987xxxx)`; the plaintext post data on the wire is only
  `{"options":"{\"nodeRecovery\":false}","type":0}` (null fields dropped),
  so the home is named only by the URL `gid`. Sent with the session 08
  copy of the invoker ([evidence/08-invoke-api.js](evidence/08-invoke-api.js),
  hooks at 15 s; command files in [evidence/08-cmds/](evidence/08-cmds/)).
- **Kind**: repetition; role; scope field (`gid`).
- **Owner control** (`O-nodealloc-ctl`, 01:45:02 UTC): `success=true`,
  `{cats:[-8630780714], nodeId:4294967302}` = node **`0x100000006`**, CAT
  `0xFD90/0xBCD6` (the CAT of the device ACLs and of `needCat`).
- **Owner repeat** (`O-nodealloc-repeat`, same second): node
  **`0x100000007`**, same CAT. Each call hands out a new node id.
- **Guest Administrator** (`G-nodealloc-ctl`, 01:45:54): node
  **`0x100000008`**, same CAT: one counter per home, shared by members.
- **Owner, URL `gid` → 28856xxxx** (the guest's own home; owner not a
  member) (`O-nodealloc-gid-guesthome`): `PERMISSION_DENIED` "No access".
  So the URL `gid` alone is checked against membership for this API
  (settles *URL gid alone* for node.alloc; for `noc.issue` the post `gid`
  was the one tested).
- **Guest Common Member** (`GCM-nodealloc`, 01:46:26; role set to Common
  Member at 01:46:15 through the owner app's own `m.life.group.member.update`
  v4.0 `{memberId:318294433, name:"Guest", role:0}` → `true`, restored with
  `role:1` → `true` at 01:46:27): `PERMISSION_DENIED`. Same split as
  `type=1` NOC and passcode (P2/P3).
- **Relation to P2**: the ids `0x100000006`–`…08` had been named in
  session 07's `type=1` NOCs; the allocator handed them out again, so a
  `type=1` issuance with a chosen node id does not reserve that id or
  advance the counter (**observed**). The ids allocated here are not used by
  any device.
- **State change**: the home's node counter advanced by three (next
  expected `0x100000009`); guest role CM and back (restored, checked with
  `m.life.group.member.get`: Guest `role:1`, `admin:true`).
- **Evidence**: [owner](evidence/08-owner-probes.out),
  [guest](evidence/08-guest-probes.out). **observed**.

### Q1 check: guest app start (session 08)

- Before: owner `acl.sync` light1 = `[CAT 0xFD90/0xBCD6, 0x0CA280D2]`;
  `acl.sync.list` lists only light1 (`syncStatus:0`, light2 absent).
- The guest app (Administrator, `control:false`) was restarted by spawn
  (~01:45:13); the hooks came up at 15 s and saw only
  `m.thing.device.bind.status.get.batch` afterwards.
- After: owner `acl.sync` for light1 **and** light2 = `[CAT, owner]`: the
  guest's app start did not put its node back into the list (**observed**,
  one start). After the CM round trip (above) light1's list was unchanged.
  Q1 stays open; the guest app start is now excluded too.

## Not explored

- **URL `gid` alone for `noc.issue`** (post `gid` kept): not tried; the
  post `gid` alone already decides (P1d). For node.alloc (no post `gid`)
  the URL `gid` is checked (P7).
- **Controller start re-issuing the 2-hour home NOC** (journal q 4): the
  request falls in the app's first seconds, before Java hooks can be set;
  a native hook on the signer would be needed. Low value (P1 shows every
  call yields a fresh 2-hour NOC for the same node); left open.
- **What re-added the guest's node to the ACL list in 07**: every
  request and event we can trigger (guest requests per role, guest app
  start, role changes, owner `type=1` with existing ids) has been excluded;
  what remains is a cloud-side event or the 07 guest's start before
  removal, which cannot be recreated without another remove/re-join cycle
  that itself changes the list. Left open for consolidation.
- **`derivation.passcode.get` with `forceRefresh:true`** and as a
  Common Member: the Common Member call was refused with `false`; `true`
  would change the device's code for everyone — skipped.
- **`acl.report` semantics** (what "synced ones" means; whether a report
  with other `subjects` changes `control`): one refused control call only
  (P5); further reports would rewrite the cloud's sync state for the
  devices, and what the cloud compares with is unknown — left open.
- **What re-added the guest's node to the cloud's ACL list between 01:20
  and 01:28** (see *Re-join and the cloud's ACL list*): open; the guest
  app's own start-up requests in the first 20 s after spawn are not
  observable with the current method.
- **Common Member opening a commissioning window over its own CASE
  session** / sending RemoveFabric: device-side, needs a guest CASE
  session; the guest has `control:false` and its node is no longer in the
  device ACLs, so not possible without restoring that first.
- **Using any obtained credential** (the 20-year NOCs for the host key, the
  passcode): validation stage, not here.
