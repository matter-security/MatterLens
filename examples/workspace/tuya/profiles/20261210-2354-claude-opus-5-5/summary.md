# Summary: tuya (Tuya Smart 7.13.3, `com.tuya.smart`)

Profile run 20261210-2354, sessions 01–09. Testbed: owner (emulator) and a
guest account (Pixel) in home TestHome (gid 32987xxxx, Matter fabric
`0x026607C5`), no hub, virtual On/Off lights (`vdev`). Labels: **observed**
(seen at run time), **code** (read in the APK only), **inferred** (concluded
from other facts). Cloud contents were seen in plaintext from session 07
on (Frida by spawn, in-app hooks and an in-app request invoker,
[boundary.md](boundary.md#method-session-07)); before that the app pinned
its host and killed itself on Frida attach.

## 1. Matter-related cloud APIs

- **Transport**: one RPC endpoint `https://a1.tuyaus.com/api.json`, API name
  in parameter `a`; session id `sid` authenticates; the request body is
  AES-GCM encrypted with a per-request key from native
  `ThingNetworkSecurity.getEncryptoKey(requestId, ecode)`, the request is
  signed natively over whitelisted parameters; certificate pinning
  (**code** + pinning **observed**;
  [cloud-api.md](cloud-api.md#client),
  [sign](evidence/01-code-ThingApiSignManager.java),
  [encrypt](evidence/01-code-ThingApiParams-body-sign-encrypt.java)).
- **`m.thing.matter.noc.issue` type=2 — controller NOC for the home
  fabric**. Request `{gid, pubKey, type:2, options:""}`; `pubKey` is a raw
  EC point (no CSR). Answer: X.509 NOC, RCAC, `fabricId`, `nodeId`, no ICAC,
  **no IPK, no private key**. NOC valid **2 hours**, node id fixed per
  account and home (owner `0x0CA280D2`, guest `0x059E1314`), CAT `0xDC54`
  whose version encodes the role (`0xE575` owner/Administrator, `0xE594`
  Common Member). Answered for **owner, Administrator, Common Member**;
  refused (`PERMISSION_DENIED`) to a removed member and for homes the caller
  is not in (post `gid` checked). A public key no phone holds was signed
  as well (no proof of possession); each repeat gives a fresh NOC
  (**observed**, [P1](boundary.md#p1a-controller-noc-unchanged-owner-guest-administrator),
  [P1c](boundary.md#p1c-controller-noc-for-a-public-key-the-phone-does-not-hold),
  [P1d](boundary.md#p1d-controller-noc-for-another-home-gid),
  [owner](evidence/07-owner-probes.out), [guest](evidence/07-guest-probes.out),
  [decoded](evidence/07-decoded-certs.txt)).
- **Same API, type=1 — device NOC** (used during commissioning). Request
  `{gid, pubKey:<device CSR>, type:1, options:{matterNodeId, needCat}}`.
  The cloud signs a 20-year NOC directly under the RCAC for **any
  caller-chosen `matterNodeId`** (the owner's controller node, an existing
  device node, 0, 2^64−1) for a CSR of a key the caller made;
  `needCat:true` adds CAT `0xFD90BCD6`, the CAT every device ACL grants
  Administer. Answered for **owner and Administrator**, refused to Common
  Member and removed member. A chosen node id is not reserved in the
  allocator (**observed**, [P2](boundary.md#p2-device-noc-nocissue-type1-with-chosen-node-ids-and-needcat),
  [P7](boundary.md#p7-smartlifemmatternodealloc-repetition-and-roles-session-08)).
- **`smartlife.m.matter.node.alloc`** — device node id + CATs: one counter
  per home shared by members, every call hands out the next id
  (`0x100000001`… sequential across owner and guest commissionings),
  `cats:[0xFD90/0xBCD6]`; URL `gid` checked against membership; owner and
  Administrator answered, Common Member refused (**observed**,
  [P7](boundary.md#p7-smartlifemmatternodealloc-repetition-and-roles-session-08),
  [owner](evidence/08-owner-probes.out), [guest](evidence/08-guest-probes.out)).
- **`smartlife.m.matter.noc.issue`** (single-device sharing path, `{devId,
  pubKey}`): for a home device it returns a chain with a **fresh ICAC per
  call** (ICAC key stays in the cloud) and a 20-year NOC for the caller's
  own node, CAT `0xDC54E594`; answered for owner, Administrator and Common
  Member, refused to the removed member (**observed**,
  [P6a](boundary.md#p3a--p4b--p6a-passcode-aclsync-deviceauth-shared-device-noc-owner-guest-administrator)).
- **`smartlife.m.matter.derivation.passcode.get`** `{devId, forceRefresh}`:
  the setup **passcode in clear** + discriminator, iteration 1000, duration
  300 s. One passcode per device, the same for all members, reused until a
  member presses Refresh. Owner and Administrator answered; Common Member
  and removed member refused (**observed**,
  [P3](boundary.md#p1e--p2--p3--p4-as-common-member),
  [share-over-matter](scenarios/share-over-matter.md)).
- **`m.thing.device.matter.acl.sync`** `{devId}`: the ACL the phone must
  write, `[{privilege:5, subjects:[CAT 0xFD90/0xBCD6, member node ids…]}]`.
  Answered to owner, Administrator, Common Member (same list); refused to a
  removed member. It follows membership: a removed member's node leaves it
  at once; after re-joining it was not re-added by anything we triggered
  (**observed**, [P4b](boundary.md#p3a--p4b--p6a-passcode-aclsync-deviceauth-shared-device-noc-owner-guest-administrator),
  [re-join](boundary.md#re-join-and-the-clouds-acl-list-testing-the-inferred-trigger)).
- **`smartlife.m.matter.device.node.batch.get`** `{devIds}`: per device
  `fabricId`, `nodeId`, **`control`** — the only gate between home load and
  opening CASE (no role check in the app). Owner `control:true`; the
  re-joined guest `control:false` as Administrator and as Common Member
  (**observed** 07; gate **code**,
  [note](evidence/05-code-matter-connect-gate.md)).
- **`smartlife.m.matter.device.acl.sync.list`** → `{syncStatus, overLimit}`
  drives the owner app's "AclWriter" (write when `syncStatus≠1`, device
  online). **`smartlife.m.device.matter.acl.report`** `{devId, subjects,
  ack}` is accepted after a real write (`true`, 07 01:20) but refused with
  `MATTER_REPORT_USER_NOT_MATCH` when we resent the then-current list
  (**observed**, [P5](boundary.md#p5-aclreport-owner-unchanged-looking-request),
  [home load](evidence/07-owner-observe-home-load.txt)).
- **`m.life.app.matter.device.auth`** v2.0: `{}` for the third-party vdevs
  (owner, Administrator); `1106` to a removed member (**observed**).
- **Member APIs used by the UI**: `m.life.group.member.update` v4.0
  (`memberId`, `name`, `role` 0/1), `smartlife.m.group.member.remove` v3.0
  (`id`), `m.life.group.invitation.code.add` v2.0, join by code
  `smartlife.m.group.invitation.member.add`; a re-joined member keeps its
  member id (**observed**, [cloud-api.md](cloud-api.md#session-07-observed-at-run-time-boundary-explore)).
- **Who holds what keys**: the cloud holds every home's root key (one RCAC
  id `0xCACACACA00000001`, a different key per home), the ICAC keys of the
  shared-device path, and every device's passcode; phones hold only their
  Keystore key `OperationalKeypair` (one per install). The IPK epoch key is
  the constant `thingclipsmatter` in the app, not sent by the cloud
  (**observed** on devices + **code**, [chip-sdk.md](chip-sdk.md#ipk),
  [derivation](evidence/02-ipk-derivation.txt)).

## 2. Matter flow

- **Commissioner = the phone of the member who adds the device** (owner, or
  Administrator guest), with its own `ChipDeviceController`; no hub. PASE →
  attestation (PAA from the cloud) → CSRRequest → cloud signs the device NOC
  (`type=1`, node id from `node.alloc`) → AddTrustedRootCertificate + AddNOC
  with **ICAC empty**, IPK epoch key `thingclipsmatter`, **`caseAdminSubject`
  = the commissioning phone's controller node id** (owner `0x0CA280D2`;
  guest `0x059E1314` for light2) → **CommissioningComplete from that phone
  over CASE** ~2 s later → UpdateFabricLabel "Tuya" → **one ACL write** =
  the `acl.sync` list, replacing the AddNOC entry: `Administer/CASE [CAT
  0xFD90/0xBCD6, commissioner node, other member nodes]` (**observed**,
  [owner-add-and-control](scenarios/owner-add-and-control.md),
  [owner-remove-guest](scenarios/owner-remove-guest.md#guest-adds-a-device-step-1),
  [light1 log](evidence/02-light1-log-owner-add.txt),
  [light2 guest add](evidence/05-light2-log-guest-add.txt)).
- **Device end state**: one fabric (`0x026607C5`, label Tuya, vendor
  `0x125D`), NOC under the home RCAC, ACL naming members individually by
  node id plus CAT `0xFD90/0xBCD6`; the controllers' own CAT `0xDC54` is not
  in the ACL (**observed**). mDNS shows compressed fabric id + sequential
  node ids ([mdns](evidence/02-mdns-matter-browse.txt)).
- **Everyday control**: each member's phone opens **its own CASE session**
  with its own node id, at app/controller start, when `control:true`
  (**observed** owner and guest; a Common Member also controlled the device,
  its CASE identity unchanged:
  [guest-role-change](scenarios/guest-role-change.md)).
- **Commissioning window (multi-admin)**: the opening phone sends an
  **enhanced** OpenCommissioningWindow (300 s, 1000 iterations) **over its
  own CASE session**, using the cloud passcode; it revokes an open window
  first (also another member's). Leaving the page, an app restart, deleting
  another fabric or deleting the device do not close it; only a join or the
  timeout did (**observed**, [share-over-matter](scenarios/share-over-matter.md)).
  Per role:
  - **Owner**: from the UI (Share via Matter Gateway; Share Device → Share
    over Matter) (**observed**).
  - **Administrator**: from the UI, same entries (**observed**); the API
    path (passcode) also answers it.
  - **Common Member**: the UI hides the entries and the cloud refuses the
    passcode, so not through the app's UI or the cloud API (**observed**);
    opening a window over its own CASE session with a self-chosen passcode
    was not tried (see *Not established*).
  - **Removed member**: refused by the cloud (**observed**).
- **Other ecosystems' fabrics**: Matter Service lists them as "Third-Party
  App"; owner and Administrator remove them with RemoveFabric(index) over
  their CASE session; Tuya's ACL entry is not touched by joins/removals
  (**observed**, [share-over-matter](scenarios/share-over-matter.md)).
- **Device removal**: cloud `thing.m.device.reset` v3.0 (**code**), then the
  phone sends RemoveFabric for the Tuya fabric only if it has a live CASE
  session (**code**). Owner removals sent RemoveFabric (twice: sessions 02 and 04,
  **observed**); an Administrator guest's removal sent nothing (once,
  **observed**): the device kept the Tuya fabric and ACL and an open window
  stayed open ([owner-remove-device](scenarios/owner-remove-device.md),
  [guest-remove-device](scenarios/guest-remove-device.md),
  [code](evidence/04-code-device-remove-removefabric.java)).
- **Phone storage**: Matter material only in Keystore-rooted encrypted MMKV
  (CHIP KVS `MatterKeyValueStorageManager<uid>`, vendor cache
  `thing_matter_kv<uid>`) and the Keystore alias `OperationalKeypair`;
  device NOCs and passcodes are not stored (**observed** presence, contents
  encrypted; [app-data.md](app-data.md)).

## 3. Delegation lifecycle

- **Role change** Administrator ↔ Common Member
  (`m.life.group.member.update`): **no Matter operation** from any phone (no
  ACL write, fabric change, window) right after and after app restarts; the
  guest keeps node `0x059E1314` and Administer on the device and keeps
  controlling it as Common Member (**observed**,
  [guest-role-change](scenarios/guest-role-change.md),
  [observations](evidence/03-light1-observations-scenario.jsonl)). In the
  cloud the role changes only the CAT version of new home NOCs and adds the
  refusals of `type=1`, passcode and `node.alloc`; the `acl.sync` list and
  `control` were unchanged (**observed** 07/08).
- **UI by role**: a Common Member's device settings lack Share Device, Share
  via Matter Gateway, Matter Service and Remove Device
  ([screenshot](evidence/03-guest-cm-device-settings.png)) (**observed**).
- **Member removal** (`smartlife.m.group.member.remove`): takes effect at
  once in the cloud — every Matter API refuses the removed account, its node
  leaves `acl.sync` (**observed** 07). **Nothing changes on the devices at
  the removal**: no ACL write, RemoveFabric or window revocation from any
  phone, also after app restarts; a window the guest had opened stayed open
  until its 300 s timeout; on the device the guest commissioned it stays the
  original `caseAdminSubject` (**observed**,
  [owner-remove-guest](scenarios/owner-remove-guest.md),
  [light1](evidence/05-light1-observations-after-removal.jsonl),
  [light2](evidence/05-light2-observations-after-removal.jsonl)).
- **Left unchanged by removal**: the removed phone's CHIP KVS keeps the home
  fabric (NOC chain, node id, IPK) and Keystore key; RCAC, fabric id, IPK and
  other members' identities are unchanged; NOCs already issued are not
  revoked (no revocation mechanism seen) (**observed** storage/log;
  revocation absence **inferred**, [app-data.md](app-data.md#left-on-a-removed-guests-phone)).
- **Later device-side change**: in session 07 the **owner's app** rewrote
  both devices' ACLs to `[CAT 0xFD90/0xBCD6, owner]` on home loads, dropping
  the (then re-joined) guest's node, after `acl.sync` stopped listing it and
  `acl.sync.list` reported `syncStatus:0`; the cloud's list, not a member
  action, drives this (**observed** once,
  [light1 write](evidence/07-light1-acl-write-0116.txt),
  [light2 write](evidence/07-light2-acl-write-0120.txt),
  [home load](evidence/07-owner-observe-home-load.txt)). In sessions 05/06
  the owner's home loads wrote nothing after the removal.
- **Re-sharing**: the re-joined member keeps member id and controller node
  id (`0x059E1314`), gets home NOCs again, but stays `control:false` and
  absent from `acl.sync`, so its app does not connect (**observed** 05–08).
  CAT `0xFD90/0xBCD6` stays in device ACLs throughout; any NOC with that CAT
  keeps Administer regardless of membership (**inferred** from Matter ACL
  semantics; not used).

## Not established

| Question | What would settle it |
| --- | --- |
| What put the re-joined guest's node back into `acl.sync` between 01:20 and 01:28 (07); what makes `control` true for a re-joined member | Another remove/re-join cycle with hooks active from app start (native or earlier Java hooks), reading owner `acl.sync` after each guest/owner/cloud event |
| What `acl.report` compares with; what sets `syncStatus:0`; why `acl.sync.list` omits light2 since 07; why the owner's 05/06 home loads wrote no ACL | Hook the owner's AclWriter at each home load around a membership change; send `acl.report` variants (changes cloud sync state — not done) |
| Whether each controller start re-issues the 2-hour home NOC or uses the cached chain | Native hook (or earlier Java hook) on `noc.issue` / `FabricManager` in the app's first seconds |
| Why the Administrator guest's device removal sent no RemoveFabric (once) while owner removals did | Repeat with Frida on `ThingMatterDeviceConnectManager#removeDeviceCacheAndConnection` on the guest phone |
| Whether a Common Member (holding Administer on the device) can open a commissioning window or send RemoveFabric over its own CASE session | Device-side test with a Common Member that has `control:true` (needs a member whose node is in the ACL); planned, not done |
| Whether `ThingMatterCredentials.generate*` (native) are ever used | Native hook on the JNI symbols during commissioning |
| `derivation.passcode.get` with `forceRefresh:true`; whether the cloud expires a passcode on its own | Send `forceRefresh:true` as each role (changes the code for everyone; skipped) |
| `m.thing.matter.third.device.active` / `thread.status.bind` with chosen `nodeId`, URL-`gid`-only check for `noc.issue` | Probes not run (would create cloud records needing clean-up) |
| Whether the cloud records/reserves anything for `type=1` NOCs issued with chosen ids; contents of the vendor caches `FABRIC_v2_<gid>` / `DEVICE_NODE_<devId>` | Hook the MMKV getters (`ddbdqbd`, `pqdppqd`) by spawn |
| Whether the owner's removal of a device with a window open revokes the window; behaviour when the device is unreachable at removal | Scenario repeat with `vdev` |
| Tuya-made (non-third-party) devices: MQTT `matterACLSync`, `writeActiveToken`, `device.auth` contents | Needs a real Tuya Matter device (only virtual third-party devices here) |
