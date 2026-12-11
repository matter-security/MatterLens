# Model notes: tuya

Profile: run 20261210-2354 (sessions 01–09), Tuya Smart 7.13.3. Model:
`Tuya.tla`, `Tuya.cfg` (written in session 02).

Citation keys: `summary` = profile/summary.md, `cloud` = cloud-api.md,
`chip` = chip-sdk.md, `boundary` = boundary.md, `app` = app-data.md,
`sc/<name>` = scenarios/<name>.md, `vn` = vendor-notes.md (person).

## Entities

Tuya has no hub: the member's phone commissions and controls devices
directly; sharing goes through the cloud alone
[summary §2, observed; vn, person].

| Entity | Kind | Holds at the start | Source |
| --- | --- | --- | --- |
| `cloud` | Cloud | The home's root key `kRoot` and RCAC `rcacId` (id `0xCACACACA00000001`, one key per home). Signs every NOC; also makes the per-call ICACs of the shared-device path (abstracted, see *Left out*). Knows the device passcodes it hands out (not modeled: owner-side Share over Matter is out of scope). | summary §1 *Who holds what keys*, observed; boundary P1d, observed |
| `ownerApp` | MobileApp | `PASECommissioner`; Keystore key `kOwner` and controller NOC `ownerNOCId` on the home fabric (node `ownerNodeId` = 0x0CA280D2, no ICAC); epoch IPK `TuyaIPK` (app constant `thingclipsmatter`); the printed setup code of each owner device. | summary §1/§2, observed; chip *IPK*, code + observed |
| `guestApp` | MobileApp (adversary) | `PASECommissioner`; epoch IPK `TuyaIPK` (constant in the app). No key or NOC on the owner's fabric until shared (it mints `OperationalKeypair` and asks `noc.issue`). Its controller node id on the owner's home is fixed per account+home: `guestNodeId` (0x059E1314). | chip *Controller identity*, code + observed; boundary P1a/P1b, observed |
| `light` | PhysicalDevice (owner device) | Commissioned by the owner before the guest is shared, as the add flow leaves it: one fabric `HomeFabric` = <<PublicKey(kRoot), HomeFabricId>>, NOC `lightNOCId` signed directly by the RCAC (no ICAC, no CAT), node `lightNodeId` (0x100000001), IPK `TuyaIPK`; ACL `{Administer/CASE [CATSubject(DeviceCAT), NodeSubject(ownerNodeId)]}` (the `acl.sync` list at that time: guest not yet a member); `setupCodeHolders = {ownerApp}`. | sc/owner-add-and-control, observed; summary §2 *Device end state*, observed; boundary P4b, observed |
| `guestDevice` | PhysicalDevice (adversary) | `FactoryNewDevice` — the guest brings a device because the Administrator role may add devices to the owner's home. | sc/owner-remove-guest *Guest adds a device*, observed; patterns.md |

One owner device suffices (two in the testbed behaved alike).

## Threat model instance

- **Sharing kinds** [vn, person; cloud *Endpoints: home sharing* /
  *single-device sharing*, code]: whole-home sharing (member with a role) and
  single-device sharing through the cloud ("Tuya Account" / link). Matter
  "Share Over Matter" is multi-admin, not a sharing kind.
- **Roles** (`HomeRoles = {"Owner", "Administrator", "CommonMember",
  "DeviceShare", "None"}`): Home Owner, Administrator, Common Member [vn
  *Roles*, person; cloud `MemberRole`, code]; custom roles are not studied
  [vn]. `"DeviceShare"` = recipient of a single shared device
  (patterns.md *Single-device sharing*).
- **`SharedRoles = {"Administrator", "CommonMember", "DeviceShare"}`**;
  each checked on its own.
- **`AdminRoles = {"Owner", "Administrator"}`**: Administrator may "manage
  and use" devices, add them (observed: guest added light2) and delete them
  (observed: sc/guest-remove-device) [vn *Roles*; summary §2/§3].
- **`WindowRoles = {}`**: Common Member — the UI hides Share Device, Share
  via Matter Gateway, Matter Service, Remove Device, and the cloud refuses
  the passcode [summary §3 *UI by role*, observed; boundary P3]. DeviceShare
  recipient — its device page shows only Device Information, Device From,
  Remove Sharing [vn *Sharing a single device*, person]. No normal role is
  offered a way into another ecosystem.
- **Guest brings a device**: yes (`guestDevice` in `AdversaryEntities`),
  because Administrator may add devices.
- **What the guest knows**: device node ids (mDNS advertises compressed
  fabric id + node ids [summary §2, observed]); `ownerNodeId` once the home
  was shared (it is in the `acl.sync` answer every member gets [boundary
  P4b, observed]) → `KnowsOwner`; its own `guestNodeId`; keys it mints;
  `TuyaIPK` (app constant).

## Facts modeled

| # | Fact | Label, source | Model element |
| --- | --- | --- | --- |
| F1 | No hub; each member's phone commissions and controls over its own CASE session. | observed, summary §2; vn | No hub entity; apps run PASE/CASE themselves. |
| F2 | Cloud holds the home root key; RCAC with no ICAC signs controller and device NOCs. | observed, summary §1, cloud `noc.issue` | `cloud` holds `PrivateKey(kRoot)`, `rcacId`; issuer cert `rcacId` in all NOC issuance. |
| F3 | IPK epoch key is the app constant `thingclipsmatter`, same for every home; cloud never sends it. | code + observed, chip *IPK*, summary §1 | One `EpochIPKPool = {TuyaIPK}`; both apps start knowing it (`epochIPKs = {TuyaIPK}`); devices learn it only through AddNOC (MatterCore keeps a device's `epochIPKs` empty); `IssueCertificate` without IPKs. |
| F4 | Apps mint a key pair (`OperationalKeypair`); the request carries only the raw public key, no proof of possession; the cloud signed a key no phone held. | code + observed, chip *Controller identity*, boundary P1c | `AppGenerateKey(app)` (GenerateKeyPair): one unbound key at a time, only while the app holds a role (every signing API refuses others); the owner already holds its NOC. |
| F5 | `m.thing.matter.noc.issue type=2`: controller NOC for the caller's fixed node id (per account+home), home fabric, any pubKey, each call a fresh NOC; answered for Owner, Administrator, Common Member; refused to removed member and non-members (post `gid` checked). | observed, boundary P1a–P1e, P1d, removal probes | `CloudIssueControllerNOC(app)`: guard `homeRole[app] \in ControllerNOCRoles`, the app holds no usable NOC for its own node yet (a repeat gives the same identity); `IssueCertificate(cloud, app, rcacId, Fresh(FreeAppCerts), "NOC", PublicKey(UnboundKeyPair(app)), HomeFabricId, NodeOf(app), {})`. `NodeOf(ownerApp)=ownerNodeId`, `NodeOf(guestApp)=guestNodeId`. |
| F6 | `noc.issue type=1`: device NOC for a CSR of any key, **any caller-chosen `matterNodeId`**, `needCat:true` adds CAT `0xFD90BCD6` (the CAT every device ACL grants Administer); 20 years; answered Owner and Administrator, refused Common Member and removed. The owner's flow uses it only for the device CSR with the `node.alloc` id, `needCat:false` (third-party device). | observed, boundary P2, summary §1; chip *Commissioning* 5, code | (a) inside the add flow (F9) as the cloud signing the device NOC; (b) for the guest's side: `CloudIssueDeviceNOC(app, nodeId, cats)` with `homeRole[app] \in AddRoles`, narrowed to `cats = {DeviceCAT}` and `nodeId = ownerNodeId` (`GuestNOCNodeIds`, needs `KnowsOwner`), for a key the app minted. Narrowing (patterns.md, values it could use): a NOC with the CAT presents every subject one without it does; with the CAT a node id adds access only where an ACL names it, and ACLs name only member nodes (list, AddNOC) and nodes the guest's side writes itself; its own node it presents with its member NOC. Benign callers do not use (b). |
| F7 | `smartlife.m.matter.node.alloc`: next device node id from one counter per home + `cats:[CAT 0xFD90/0xBCD6]`; Owner and Administrator; Common Member refused; chosen ids in F6 are not reserved. | observed, boundary P7 | `Fresh(FreeDeviceNodeIds(device))` in the add flow (`DeviceNodeIds` excludes the controller node ids), guarded by the add roles. The `cats` value is the `DeviceCAT` constant; it enters devices only through the `acl.sync` list (F10). |
| F8 | `smartlife.m.matter.noc.issue {devId, pubKey}`: chain with a fresh ICAC (key stays in the cloud) and a 20-year NOC for the caller's own node id, CAT `0xDC54E594`, home fabric; answered Owner, Administrator, Common Member (also for home devices not shared on their own); refused removed. Used by a single-device-share recipient. | observed, boundary P6a, P1e; cloud, code | `CloudIssueSharedDeviceNOC(app)`: guard `homeRole[app] \in SharedNOCRoles` (Owner, Administrator, CommonMember, DeviceShare); NOC for `NodeOf(app)` on `HomeFabricId`, signed under the RCAC (ICAC abstracted, see *Left out*), no CAT (DC54 abstracted); same once-per-app guard as F5. It is what gives a DeviceShare recipient a NOC. |
| F9 | Commissioning: commissioner = phone of Owner or Administrator; PASE with the code it knows → cloud signs device NOC under RCAC (type=1, `node.alloc` id, no CAT) → AddNOC with ICAC empty, IPK `thingclipsmatter`, **CaseAdminSubject = the commissioner's controller node id** → CommissioningComplete from the same phone over CASE → one ACL write of the `acl.sync` list. Guest (Administrator) add: same, with the guest's node. | observed, summary §2; sc/owner-add-and-control; sc/owner-remove-guest; chip *Commissioning*, code | `AddDevice(app, device)`: `homeRole[app] \in AddRoles`, `CommissionOverPASE(app, device, cloud, rcacId, Fresh(FreeDeviceCerts(device)), Fresh(FreeDeviceKeys(device)), HomeFabricId, Fresh(FreeDeviceNodeIds(device)), NodeSubject(NodeOf(app)), TuyaIPK)` (device node ids never a controller's: F7); `CompleteCommissioning(app, device)` = `CommissioningCompleteOverCASE(app, …)` by the commissioner over its CASE session; then `SyncACL(app, device)` (F10). Devices: `light` after a reset or removal (re-add), `guestDevice`. |
| F10 | `m.thing.device.matter.acl.sync {devId}`: the ACL the phone writes, `[{privilege:5, subjects:[CAT 0xFD90/0xBCD6, member controller node ids…]}]`; the phone writes the whole ACL attribute (replacing the fabric's entries, including the AddNOC entry) over CASE and reports it. Same list for Owner, Administrator, Common Member; refused to removed. | observed, boundary P4b, P3a; summary §2; chip *Other Matter operations*, code | Operator `ACLList` = `{CATSubject(DeviceCAT), NodeSubject(ownerNodeId)} \cup (IF guestInACLList THEN {NodeSubject(guestNodeId)} ELSE {})`. `SyncACL(app, device)`: `homeRole[app] \in ACLSyncRoles`, device settled and on `HomeFabric`, its entries there differ from the list; the app's CASE session on `HomeFabric` with Administer; replaces the device's entries on `HomeFabric` by `ListEntry` = `[HomeFabric, Administer, CASE, ACLList]` (inline write guarded by `CheckACLViaCASE`). Owner devices only (the list on the guest's own device changes nothing counted). |
| F11 | The cloud's list follows membership: a member's node is in it (also as Common Member); removal takes it out at once; after re-joining the node stayed absent through every request tried. | observed, summary §1 `acl.sync`, §3 *Re-sharing*; boundary *Re-join* | Vendor variable `guestInACLList \in BOOLEAN`: Init FALSE; `ShareHome` from `"None"` sets TRUE; from `"Removed"` leaves it FALSE; removal sets FALSE. |
| F12 | Owner's "AclWriter": on a home load, for an online device whose `acl.sync.list` reports `syncStatus≠1`, the owner's phone writes the `acl.sync` list and reports it. Seen once (07, dropped the re-joined guest's node); in 05/06 the owner's home loads wrote nothing after removal. | observed once, summary §3 *Later device-side change*; chip, code | `SyncACL(ownerApp, light)` may fire at any time the owner has a CASE session and the device's Tuya-fabric ACL differs from `ACLList` (nondeterministic; see Assumption A1). Also covers the post-commissioning write by the owner. |
| F13 | Everyday control: each member's phone opens its own CASE session with its own NOC; the app's only gate is `control` from `device.node.batch.get` (client side, no role check; owner true, re-joined guest false). | observed + code, summary §1/§2; chip *Observed 05* | `EstablishCASEToDevice(app, device)`: a phone with a usable NOC, one session per (initiator, device, fabric); the owner to owner devices, the guest's app to every device with any NOC it holds (it ignores the client gate) and may close its sessions (`CloseCASESession`) to reopen with another NOC; `DirectToggle(app, device)` via `Toggle`. The `control` flag is not modeled (client-side only). The guest's device does not initiate CASE (see *Left out*). |
| F14 | Multi-admin window ("Share via Matter Gateway" / "Share over Matter"): the opening phone (Owner or Administrator; Common Member refused by UI and cloud) fetches the device passcode from `derivation.passcode.get` and sends an enhanced OpenCommissioningWindow over its own CASE session, revoking an open window first; leaving, restart, RemoveFabric of another fabric, removal of the member or deletion of the device do not close it. | observed, sc/share-over-matter; summary §2; boundary P3 | `ShareOverMatter(app, device)`: guest's app, `homeRole[app] \in PasscodeRoles` (cloud passcode guard), window closed, over its CASE session with Administer: `OpenCommissioningWindowFor(app, device, cs, cloud)` (the cloud's passcode). The code reaches the app through F15 (`GetSharePasscode`), a second step. Only the guest's side uses it (owner multi-admin is out of scope). Nothing closes the window except a join. The phone's revoking an already open window first is left out (see *Left out*). |
| F15 | `derivation.passcode.get` returns the passcode in clear to any Owner/Administrator member, one passcode per device shared by members, without opening a window. | observed, boundary P3a, summary §1 | `GetSharePasscode(app, device)` = `PassWindowCode(cloud, app, device)`, guarded by `homeRole[app] \in PasscodeRoles` and `cloud \in windowCodeHolders` (a window opened with the cloud's passcode is open). |
| F16 | Other ecosystems' fabrics are listed in Matter Service; Owner and Administrator remove them with RemoveFabric over CASE. | observed, sc/share-over-matter | Not modeled as an owner action (owner multi-admin out of scope; WindowRoles = {} so a guest fabric on the device is caught by the escalation property anyway). Guest's side may use `RemoveFabric` through generic Matter (not needed). |
| F17 | Device removal: cloud `thing.m.device.reset`, then the phone sends RemoveFabric of the Tuya fabric if it has a live CASE session; owner removals did (twice), the device returned to uncommissioned. An Administrator guest's removal sent nothing. | observed, sc/owner-remove-device, sc/guest-remove-device; chip, code | `OwnerRemovesDevice(device)`: `RemoveFabric(ownerApp, device, cs, HomeFabric)` over the owner's CASE session (MatterCore: removing the last fabric opens the window with the setup code; the vdev showed no window — Matter semantics stay as MatterCore has them). The owner may add the device again (`AddDevice`). The guest's removal changes no device state: not modeled (cloud record only). |
| F18 | Member removal: takes effect at once in the cloud (every Matter API refuses the account; node leaves `acl.sync`); **nothing changes on the devices** (no ACL write, RemoveFabric or window revocation; an open window stays open); removed phone keeps its NOC chain, key, IPK; issued NOCs not revoked. | observed, summary §3; sc/owner-remove-guest; app *Left on a removed guest's phone* | `RemoveMember == RecordRevocation /\ guestInACLList' = FALSE /\ UNCHANGED coreVars`. All cloud APIs guard on the role, so `"Removed"` is refused. |
| F19 | Re-sharing: same member id and controller node id; gets home NOCs again; stays out of `acl.sync`. | observed, summary §3 *Re-sharing*; boundary *Re-join* | `ShareHome(role)` from `"Removed"`: `GrantGuest(role)`, `guestInACLList` unchanged (FALSE); `NodeOf(guestApp)` is the same constant. |
| F20 | Role change Administrator ↔ Common Member: no Matter operation; only the CAT version of new home NOCs and the cloud refusals change. | observed, summary §3; sc/guest-role-change | Not an action: `GrantGuest` sets one role per share. The role's effects are the cloud guards per role. (A guest shared as Common Member still gets its node into device ACLs through F10/F12.) |
| F21 | Single-device sharing through the cloud; recipient controls the device but cannot share it on. | person, vn *Sharing a single device*; code, cloud `thing.m.sharing.*` | `ShareHome("DeviceShare")` (`GrantGuest`) with A2–A4; removal is `RemoveMember` (F18). |
| F22 | During the share the guest may physically handle owner devices (reset, read setup code); the guest's side may write ACLs / open windows over sessions it holds. | ThreatModel | `ThreatNext` as in the template. |

## Assumptions

| Vendor behavior not established | Behavior modeled | Why (what the profile or vendor notes lean to) |
| --- | --- | --- |
| A1. When the owner's AclWriter runs (what sets `syncStatus:0`); it ran once (07) and not in 05/06. | `SyncACL(ownerApp, device)` is enabled whenever the owner holds a CASE session with Administer on the device and its home-fabric ACL differs from `ACLList`. TLC explores both runs where it fires and where it does not. | Observed write of exactly the cloud list on a home load (summary §3); code: AclWriter writes when `syncStatus≠1` (chip *Other Matter operations*). |
| A2. DeviceShare recipient's node in the device ACL. | While shared, `ACLList` includes `guestNodeId` (same `guestInACLList` logic as a member). | vn: the recipient "controls the device"; for third-party Matter devices control is the phone's own CASE (F13), so its node must be granted by the cloud's list (F10). Not tested in the profile. |
| A3. Which APIs answer a DeviceShare recipient. | Answered: `smartlife.m.matter.noc.issue` (its purpose, F8), `acl.sync`. Refused: `noc.issue` type=1/type=2 and `node.alloc` (home `gid` checked against membership), `derivation.passcode.get` (no Share over Matter on the recipient's page). | boundary P1d/P7 (non-member gid refused); vn (recipient page offers no sharing); cloud (`smartlife.m.matter.noc.issue` is the shared-device path). |
| A4. Effect of removing a single-device share. | As member removal: cloud refuses the account, its node leaves `ACLList`, nothing on the device. | Same cloud design as F18; no device-side action for member changes in code (cloud *Matter side*). |
| A5. The DeviceShare recipient's controller node id. | The same constant `guestNodeId` (one node id per account on the owner's fabric). | F8 answers use "the caller's own node id" (boundary P6a); the home node id is fixed per account+home. |

## Left out

- **Owner's own multi-admin** (owner Share over Matter, removing third-party
  fabrics): out of scope by the task; therefore the per-device cloud
  passcode reuse across later owner windows is not modeled.
- **CAT `0xDC54`** in controller NOCs (version by role): no device ACL names
  it and no flow writes it; it cannot change `CheckACL`. Controller NOCs
  carry no CAT in the model.
- **Per-call ICAC** of `smartlife.m.matter.noc.issue`: its key stays in the
  cloud and it chains to the same RCAC; signing directly under the RCAC gives
  the same ACL outcome with fewer certificates.
- **Certificate validity** (controller NOCs 2 h, device / shared NOCs 20 y):
  MatterCore has no time; no NOC is modeled as expiring.
- **`device.node.batch.get` `control` flag, `acl.sync.list`, `acl.report`,
  `device.auth`, MQTT `matterACLSync`** (Tuya-made devices only; only
  third-party devices here): client-side gates or reporting that do not
  change credentials, ACLs or sessions. `control` would restrict only the
  benign app; the guest's side ignores it.
- **Attestation, PAA, network provisioning, fabric label, cloud device
  records** (`third.device.active`, `thing.m.device.reset` record side),
  UpdateFabricLabel.
- **Window timeout (300 s), fail-safe timer**: effects over time; a window
  closes only by join or revoke.
- **The guest's own Tuya home / fabric** (P1d): a device the guest moves to
  its own home leaves the owner's home and is not counted.
- **Guest device removal via cloud** (F17 guest branch): device state
  unchanged; nothing to model.
- **Role change** within one share (F20): one role per check.
- **The phone revoking an open window before Share over Matter** (F14):
  ShareOverMatter needs a closed window. Revoking would only close a window
  (and abort a commissioning), never give the guest's side more.
- **Closing CASE sessions by the owner**: the owner's phone keeps a session
  once open; closing never gives a party more. The guest's app may close
  its own (to reopen with another NOC).
- **The guest's device initiating CASE**: what it could do over a session
  (write ACL entries, toggle) the guest's app can do over its own sessions;
  the properties count the device's capability without a session
  (`CanExerciseOn`). Its node id stays usable in the guest's ACL writes
  (`AdversaryWriteACL`).
- **The guest's other F6 parameter values** (no CAT; node ids other than the
  owner's): dominated by the one modeled (see F6).
- **Which pool id goes where**: ids are opaque; the cfg sets aside the apps'
  NOC and key ids (`AppCertIds`, `AppKeyIds`) and the guest device's
  (`gdNOCId`, `kGD`, `gdNodeId`) so that the order of issuance does not
  multiply states.
- **Third-party device registration with chosen `nodeId`**
  (`third.device.active`, `thread.status.bind`): not probed, no effect on
  device credentials established.

## Library changes

None. The whole-list ACL write (F10) is written inline in the vendor action
(`SyncACL`) with a `CheckACLViaCASE` guard rather than as a library change.

## Witnesses

- `NeverGuestAddsDevice`: the guest's own device is in the home, settled
  (an Administrator guest adds a device; sc/owner-remove-guest).
- `NeverSharedGuestControls`: while shared, the guest can control an owner
  device (summary §2; vn for a shared device; A1/A2).
- `NeverOwnerRemovesDevice`: an owner device left the home by the owner's
  deletion (no fabric, the guest never had its setup code;
  sc/owner-remove-device).
- Library: `NeverCommissioned` (violated in Init: the light starts
  commissioned), `NeverToggled`, `GuestNeverDelegated`.

## Checks

Session 02 (`tlc-out/`):

| Check | Result |
| --- | --- |
| cfg invariants (`CoreStructuralInvariant`, `HomeTypeOK`, `TuyaTypeOK`), all roles | OK, 376 601 states, 97 s |
| same, `SharedRoles={"Administrator"}` | OK, 223 473 states, 58 s |
| same, `{"CommonMember"}` / `{"DeviceShare"}` | OK, 1 053 states each, 1 s |
| `NeverCommissioned`, `NeverToggled`, `GuestNeverDelegated` | VIOLATED (reachable) |
| `NeverGuestAddsDevice`, `NeverSharedGuestControls` (also per CommonMember, DeviceShare), `NeverOwnerRemovesDevice` | VIOLATED (reachable) |
