# CHIP SDK use: tuya

All facts **code** (session 01) unless marked. Consolidated view:
[summary.md](summary.md). Session 02 observed
commissioning, control and removal on virtual devices: see *Observed at run
time* below, which confirms or corrects the code facts. Paths relative to
`apks/7.13.3/decompiled/jadx/sources/`.

## SDK

- **Packaging**: the connectedhomeip Android controller, with its Java
  wrapper in the APK (`chip.devicecontroller.*`, `chip.platform.*`, Kotlin
  cluster classes in `chip.devicecontroller.cluster.*`) and one native
  library `lib/arm64-v8a/libCHIPController.so` (13.4 MB). Tuya adds JNI entry
  points to that library: `com.thingclips.sdk.matter.control.ThingMatterController`
  (DP engine, `writeActiveToken`, `getScopedNodeId`, …) and
  `com.thingclips.sdk.matter.presenter.ThingMatterCredentials`
  (`generateRCAC`, `generateICAC`, `generateNOC`, `generateNOCWithCAT`,
  `generateNodeOperationalCertificate[WithCAT]`, `sessionExpired`)
  ([strings](evidence/01-native-libchipcontroller-strings.txt)).
- **Version**: no version string in the library. `ChipClusters` contains
  clusters added in Matter 1.5 (ClosureControl, SoilMeasurement,
  CommodityTariff, CameraAvStreamManagement) and AmbientContextSensing, so it
  is a connectedhomeip snapshot of 1.5 or later (**inferred**).
- **Vendor code**: `com.thingclips.sdk.matterlib` (obfuscated; controller
  manager `bpbbqdb`, commissioner `dqddqdp`, cloud APIs `pqpbdqq`),
  `com.thingclips.sdk.matter.*` (presenters, NOC issuer, keypair, clusters).
- **Second path**: Google Play Services Matter commissioning. The app
  registers `com.thingclips.matter.support.MatterSupportCommissioningService`
  (GMS `CommissioningService.Callback`). GMS commissions the device onto its
  own fabric, then hands it to the app, which commissions it onto the Tuya
  fabric. The app sends `sendCommissioningComplete` back to GMS
  (`matterlib.qpqbbpp#pdqppqb`, `defpackage.f8q`).
- The native generators in `ThingMatterCredentials` have **no Java callers**
  in this APK. Only `sessionExpired` is used. The app never generates RCAC,
  ICAC or NOC locally in the paths read (**code**). Whether a plugin or
  reflection uses them is open.

## Commissioning

Who commissions: **the phone** (its own `ChipDeviceController`). No hub is
needed. Path (Tuya-made and third-party devices, BLE / mDNS / NFC / Thread):

1. **Fabric init**: `presenter.pdqppqb#initFabric(gid)`. It loads `FABRIC_v2_<gid>`
   from MMKV or calls `m.thing.matter.noc.issue type=2` (controller NOC, see
   *Controller identity*), then creates the main controller
   (`matterlib.bpbbqdb#bppdpdq(FabricInfo)`).
2. **Node id**: `smartlife.m.matter.node.alloc` returns `nodeId` and `cats`
   (`matterlib.qqqpdpb#bdpdqbp(DiscoveryResult,long,…)`). The **cloud**
   chooses the device's node id. The phone stores `cats` in
   `MatterNocChainIssuer.setCats`. For gateway devices `shouldUseCat()`,
   otherwise `shouldNotUseCat()`
   (`presenter.matterservice.pdqppqb$pbpdpdp#pdqppqb(MatterNodeId)`).
3. **PASE and commissioning**: `matterlib.dqddqdp#…commissionDevice`
   ([excerpt](evidence/01-code-dqddqdp-commissionDevice.java)) sets the
   commissioner on `MatterNocChainIssuer` and drives the SDK's
   `pairDevice` / `pairDeviceWithAddress` / `commissionDevice`
   (wrapper `matterlib.pqdbppq`). Fail-safe 180 s
   (`setFailsafeTimerSeconds(180)`).
4. **Attestation**: `AttestationTrustStoreDelegate` = `matterlib.pbqpqdq`.
   PAA certificates come from `m.thing.matter.paa.cert.get`, and the cloud
   also checks the chain with `m.thing.matter.device.attestation.pki.check`.
5. **Device NOC: issued by the cloud.** `MatterNocChainIssuer#onNOCChainGenerationNeeded`
   ([copy](evidence/01-code-MatterNocChainIssuer.java)) takes the device's
   CSR and calls `m.thing.matter.noc.issue` with `type=1`, `gid`,
   `pubKey`=CSR (Base64), `options={"matterNodeId":nodeId,"needCat":…}`.
   It then calls `onNOCChainGeneration` with:
   - `rootCertificate` = the home fabric's RCAC (from the controller's
     `FabricInfo`);
   - `intermediateCertificate` = **empty**;
   - `operationalCertificate` = the NOC from the cloud;
   - `ipk` = the constant `"thingclipsmatter"` (see *IPK*);
   - **`adminSubject` = the commissioning phone's own controller node id**
     (`FabricInfo.nodeId`).

   So `CaseAdminSubject` in AddNOC is the commissioning account's controller
   node id, not a CAT (**code**).
6. **CommissioningComplete**: sent by the SDK's commissioner on the phone
   (`onCommissioningComplete` callback in `dqddqdp`, line ~282). On the GMS
   path the app additionally reports completion to GMS.
7. **After commissioning**:
   - **Commissioning ACL write** (`MatterClustersOperate#bdpdqbp(long,
     ArrayList<Long>, DefaultClusterCallback)`;
     [excerpt](evidence/01-code-MatterClustersOperate-commissioning-acl.java)):
     reads `CurrentFabricIndex`, then **writes the whole ACL attribute**. The
     entries are privilege **5 (Administer)**, authMode **2 (CASE)**, up to 4
     subjects per entry, at most 3 entries. The subjects are the phone's
     controller node id plus every CAT from `node.alloc`. Writing the
     attribute replaces all entries of that fabric (Matter list write), so the
     AddNOC admin entry is replaced by this list (**inferred** from Matter
     semantics, to observe).
   - **Tuya-made devices**: `writeActiveToken` (native) writes the Tuya cloud
     activation token over the Matter session (Wi-Fi), or over BLE. The device
     then activates itself with the Tuya cloud.
   - **Third-party devices**: `m.thing.matter.third.device.active` registers
     the device (with the `nodeId`). Then `writeFabricNameAndACL`
     (`dqddqdp#bdpdqbp(DeviceBean,long)`) writes the fabric label and calls
     `writeAccessControlList` (below).

## Other Matter operations

- **Cloud-driven ACL write, third-party devices**
  (`presenter.pdqppqb#writeAccessControlList` → `$pqdbppq`): it fetches
  `m.thing.device.matter.acl.sync` → `[{privilege, subjects[]}]`, reads
  `CurrentFabricIndex`, and writes the ACL attribute with entries
  `{privilege, authMode=2, subjects, targets=null, fabricIndex}`. It packs
  64 subjects per entry for Tuya-made devices and 4 otherwise, at most 3
  entries. On success it reports the subjects with
  `smartlife.m.device.matter.acl.report` (`ack=1`) and reads the ACL back
  (logged only). So the **cloud decides the device's ACL subjects** and the
  phone that holds a CASE session writes them (**code**). Triggered after
  commissioning; other triggers are open. **Session 06 (code)**: a second
  trigger is the home page's AclWriter. On every device-list load it asks
  `thing.m.matter.device.acl.sync.list` and writes the ACL to each online
  third-party device whose `syncStatus != 1` and not `overLimit`
  ([note](evidence/06-code-acl-sync-status-hint.md)). No such write was
  observed after the guest's removal and re-share (owner restarts and home
  loads in 05 and 06), so the cloud did not mark those devices as needing a
  sync for the owner (**inferred**).
- **Device-side ACL sync, Tuya-made devices**
  (`presenter.pdqppqb#notifyAccessControlList`): when the cloud reports
  `control=false` for this phone and the device is cloud-online, the app sends
  MQTT `{"reqType":"matterACLSync","data":{"channel":1[, nodeIds]}}`
  (protocol 22) to the device, which then updates its own ACL (**code**;
  device behaviour **inferred**).
- **Everyday control**: each phone opens its own CASE sessions to the device
  with its own controller NOC (`ThingMatterDeviceConnectManager#addOperationalDevice`,
  keyed `<compressedFabricId>-<nodeId>`) when `device.node.batch.get` says
  `control=true`. Tuya-made devices can also be controlled over Tuya's
  cloud/LAN channels (`publishCommandInPipeline` picks the channel from the
  device's `communicationModes`).
- **OpenCommissioningWindow** ("Share Over Matter"):
  `ThingMatterMultipleFabricDevice` gets `passcode` / `iteration` /
  `discriminator` / `duration` from `smartlife.m.matter.derivation.passcode.get`,
  then calls `openPairingWindowWithPINCallback` (ECM with a verifier derived
  from the cloud's passcode) or sends `getOpenParingWindowCommand` through the
  pipeline ([excerpt](evidence/01-code-ThingMatterMultipleFabricDevice-ocw.java)).
  `revokeCommissioningCommand` exists.
- **RemoveFabric**:
  - `ThingMatterMultipleFabricDevice#removeFabric(fabricIndex)`: the user
    removes another ecosystem's fabric from the device's Matter sharing page
    (`MatterShareManagerFragment`, `MatterSharedDetailActivity`), sent through
    the pipeline or by `matterlib.ddbbppb` over CASE.
  - `MatterClustersOperate#bdpdqbp(long)` (`bpbbqdb` runnable): reads the
    current fabric index and removes **its own** fabric. Callers not traced
    yet; presumably used on device removal (open).
- **No Matter action on member changes**: nothing in the home member code
  (`com.thingclips.sdk.home.o000000O`) touches a device, a fabric or a
  certificate (**code**).

## Controller identity

- **Key pair**: Android Keystore, alias **`OperationalKeypair`**, EC
  secp256r1, purpose SIGN (4), digests SHA-256/384/512. No attestation
  challenge is set, and no key attestation is sent. One key per app install,
  shared across homes and accounts on that phone (the alias does not depend
  on the uid) (`com.thingclips.sdk.matter.util.OperationalKeypairDelegate`;
  [copy](evidence/01-code-OperationalKeypairDelegate.java)).
- **No CSR**: `createCertificateSigningRequest()` returns an empty array. The
  cloud receives only the raw public key (`getPublicKey()` = EC point from
  `SubjectPublicKeyInfo`), so it has no proof that the phone holds the key
  (**code**).
- **Controller NOC**: from `m.thing.matter.noc.issue type=2` (`gid`,
  `pubKey`). The response gives `rcac`, `icac` (optional), `noc`, `fabricId`,
  `nodeId`. `ControllerParams`: keypair delegate = Keystore key,
  `fabricId`, `adminSubject=nodeId`, `controllerVendorId=4701` (0x125D),
  random UDP port 20000–29999 (`matterlib.bpbbqdb#bdpdqbp(FabricInfo)`;
  [copy](evidence/01-code-matterlib-bpbbqdb-controller-manager.java)). The
  CSA vendor id can be overridden by the `csa_vid` string resource / cloud
  config (`getMatterCSAVid`). **Observed (07)**: X.509 NOC, node id fixed
  per account and home, CAT `0xDC54` (version `0xE575` owner/Administrator,
  `0xE594` Common Member), issuer RCAC `0xCACACACA00000001`, no ICAC, valid
  2 hours ([decoded](evidence/07-decoded-certs.txt)).
- **Per member**: every account viewing the home calls `initFabric(gid)`
  with its own phone key (**code**), and the cloud answers `type=2` for
  owner, Administrator and Common Member with that member's own node id
  (**observed** 07, [boundary.md](boundary.md#p1a-controller-noc-unchanged-owner-guest-administrator)).
- If the CHIP fabric table is full (`CHIP Error 0x0000000B`), the app clears
  its Matter KVS and retries (`bpbbqdb#pdqppqb(FabricInfo)`).

## IPK

- **Hard-coded**: `matterlib.bpbbqdb.dpdbqdp` = bytes
  `{116,104,105,110,103,99,108,105,112,115,109,97,116,116,101,114}` = ASCII
  **`thingclipsmatter`** (16 bytes). It is passed as `setIpk(...)` both for the
  controller (`bpbbqdb#bdpdqbp(FabricInfo)`) and for every device AddNOC
  (`MatterNocChainIssuer$bdpdqbp#onSuccess`). It is the same for every home,
  fabric and account, and the cloud does not send it (`FabricInfo` has no IPK
  field) (**code**).
- The operational group key is derived from this epoch key and the
  compressed fabric id, per the spec (**inferred**). The string is not in
  `libCHIPController.so`.

## Observed at run time (session 02)

From [owner-add-and-control](scenarios/owner-add-and-control.md) and
[owner-remove-device](scenarios/owner-remove-device.md); device side from the
virtual devices, controller side from the app's CHIP log (logcat tag
`thing-matter`). Cloud traffic was not observable (pinning, no Frida).

- **Commissioner = the owner's phone** (PASE from the emulator). Sequence:
  reads, ArmFailSafe 180 s, SetRegulatoryConfig, 2× CertificateChainRequest,
  AttestationRequest, ArmFailSafe, CSRRequest, AddTrustedRootCertificate,
  AddNOC, then CommissioningComplete over CASE ~2 s after AddNOC, subscribe,
  `UpdateFabricLabel("Tuya")`, read `CurrentFabricIndex`, one ACL write
  ([log](evidence/02-light1-log-owner-add.txt)). Confirms *Commissioning*
  steps 3–7 (**observed**).
- **AddNOC**: `caseAdminSubject` = node `0x0CA280D2` (the owner phone's
  controller node id), `adminVendorId` `0x125D`, **ICAC 0 bytes**, IPK epoch
  key `thingclipsmatter` (**observed**; matches code).
- **Device NOC chain**: NOC (node `0x0000000100000001`, second device
  `0x0000000100000002`, fabric `0x026607C5`, no CATs, 20-year validity from
  issuance) signed **directly by RCAC `0xCACACACA00000001`** (self-signed,
  valid 2023-02-21 → 2043-02-16). The controllers log "Intermediate CA is not
  needed", so the controller chains have no ICAC either
  ([decoded](evidence/02-light1-certs-decoded.txt)) (**observed**).
- **Operational IPK** `3c0c79d8…8f04` = derived from `thingclipsmatter`,
  fabric id 40241093 and the RCAC key ([derivation](evidence/02-ipk-derivation.txt))
  (**observed**).
- **ACL after commissioning**: the single post-commissioning write replaces
  the AddNOC entry with one entry `Administer / CASE / [CAT 0xFD90 v0xBCD6,
  node 0x0CA280D2 (owner), node 0x059E1314 (guest)]` (**observed**). Only
  one ACL write happens: either the commissioning write and the `acl.sync`
  write coincide, or one of them is skipped; the guest's node id in it
  indicates a cloud-provided list (**inferred**, see open questions).
- **Controller identities** (from the phones' fabric tables):
  owner phone: fabric `0x026607C5`, node `0x0CA280D2` (KVS index 1);
  guest phone: fabric `0x026607C5`, node `0x059E1314` (index 2), plus a
  second fabric `0x01E1B4B3` with node `0x10000` (index 1). Both controller
  NOCs carry **CAT `0xDC54` v`0xE575`** (seen in their CASE subjects on the
  device). Both identities existed before this run (Matter stores unchanged
  since the session-01 baseline) (**observed**).
- **Everyday control is local CASE from each member's phone** with its own
  node id: owner `0x0CA280D2`, guest `0x059E1314`, each with a subscription
  (**observed**). The guest's app opened its session only after an app
  restart (**observed**).
- **Device removal in the app sends RemoveFabric** (fabric index 1) from the
  owner's phone over CASE; the device returns to the uncommissioned state
  (**observed**). This is the `MatterClustersOperate#bdpdqbp(long)` path
  (**inferred**, not hooked).
- `ThingMatterCredentials.generate*`: not checked (no Frida). The observed
  chains (cloud RCAC from 2023, no ICAC) give no sign of local generation
  (**inferred**).

## Observed at run time (session 03)

From [guest-role-change](scenarios/guest-role-change.md):

- **Role change Administrator ↔ Common Member: no Matter operation**. No ACL
  write, fabric change or window on the device, after the change, after
  owner and guest app restarts and after the owner opened the device
  (**observed**, [observations](evidence/03-light1-observations-scenario.jsonl)).
- **Controller identity is role-independent**: the guest's controller kept
  node `0x059E1314` + CAT `0xDC54/0xE575` on fabric `0x026607C5` as Common
  Member, and its commands were accepted with the unchanged Administer ACL
  entry (**observed**).
- **Every controller start re-installs the NOC chain**: on both phones the
  CHIP log shows `retrieved from storage` → `Validating NOC chain` →
  `Updated fabric at index …` with an unchanged node id at each app start
  (sessions 02 and 03), followed by `setUseJavaCallbackForNOCRequest()`
  (**observed**; [guest](evidence/03-guest-logcat-thing-matter.txt),
  [owner](evidence/03-owner-logcat-thing-matter.txt)). This fits
  `initFabric(gid)` handing a NOC chain (cached or freshly issued) to the SDK
  at each start (**inferred**).
- **App restart opens CASE**: each phone's app restart opened a new CASE
  session to the device with two subscriptions, without opening the device
  (**observed**).

## Observed at run time (session 04)

From [share-over-matter](scenarios/share-over-matter.md) and
[guest-remove-device](scenarios/guest-remove-device.md):

- **OpenCommissioningWindow is sent by the phone of whoever opens the share
  page** (owner or Administrator guest), over that phone's own CASE session:
  enhanced window, timeout 300 s, iterations 1000, 32-byte salt; preceded by
  a read of SupportedFabrics / CommissionedFabrics / **WindowStatus**, and,
  if WindowStatus = 1, by **RevokeCommissioning** (**observed**;
  [owner](evidence/04-light1-log-owner-open-window.txt),
  [guest](evidence/04-light1-log-guest-open-window.txt)). This confirms the
  `openPairingWindowWithPINCallback` (ECM over CASE) branch of
  `ThingMatterMultipleFabricDevice`, not the pipeline/cloud branch, for a
  LAN-reachable device (**observed** + **code**). The verifier/salt are
  generated per opening, but the passcode is the cloud's: the same code and
  discriminator came back across accounts and reopenings (**observed**).
- **Matter Service** reads `OperationalCredentials.Fabrics` unfiltered and
  lists the other fabrics as "Third-Party App"; Delete sends
  **RemoveFabric(thatIndex)** from the remover's phone (owner and
  Administrator, **observed**). It does not revoke an open window
  (**observed**).
- **What does not close a window**: leaving the page, app force-stop and
  restart, RemoveFabric of another fabric, deletion of the device by a guest
  (**observed**).
- **Device removal by an Administrator guest sends no Matter command** (once;
  the owner's removal sent RemoveFabric both times it was done, sessions 02
  and 04): no
  RemoveFabric, no RevokeCommissioning; the device keeps the Tuya fabric and
  ACL, and no phone connects to it afterwards (**observed**,
  [log](evidence/04-light2-log-guest-remove.txt)). The owner's removal does
  send RemoveFabric (session 02).
- **Code of the removal path** (**code**,
  [excerpt](evidence/04-code-device-remove-removefabric.java)): the UI
  (`DeviceRemoveService`, no role check) → `AbsThingDevice#removeDevice` →
  cloud `thing.m.device.reset` v3.0 (`devId`, flag false); only **after the
  cloud call succeeds**, `ThingMatterDeviceConnectManager#removeDeviceCacheAndConnection`
  sends RemoveFabric (via `MatterClustersOperate#bdpdqbp(long)`, reading
  CurrentFabricIndex) if the phone has a controller for the device's fabric
  **and a live `ConnectedNode` (CASE session) in its map** and the device is
  not a Tuya-native Matter / gateway child (those are only disconnected). It
  never opens a session for this, and errors are only logged. The same
  method runs on other members' phones on a device-deleted event
  (`onEventMainThread(a4f)`). The lookup removes the node from the map and
  calls `invalidatePointer()` on it before the RemoveFabric runnable uses
  `devicePointer`.
- **Inferred** from both: the guest phone did have a CASE session with
  subscriptions to light2 at the removal (vdev state), and one subscription
  was shut down at the moment of removal on each phone, so the removal path
  ran up to `qddqppb()`; why RemoveFabric was then not sent is open
  (hypotheses in *Open questions*).
- **Device node ids are sequential per home fabric**: light1 `0x100000001`,
  light2 in session 02 `0x100000002` (see [light2 certs](evidence/02-light2-certs-decoded.txt)),
  light2 again in session 04 `0x100000003`, then `0x100000004` (**observed**; the cloud's
  `node.alloc` decides them, **code**).

## Observed at run time (session 05)

From [owner-remove-guest](scenarios/owner-remove-guest.md):

- **Guest (Administrator) commissioning** is the same flow as the owner's,
  with the guest's identity: the guest phone runs PASE → AddNOC with
  `caseAdminSubject = 0x059E1314` (guest node) (the device itself creates
  the entry `[Administer: 0x059E1314]` from it; vdev marks it `source
  local`, consolidation 09) → CommissioningComplete over the guest's CASE → CASE ACL
  write `[CAT 0xFD90/0xBCD6, 0x059E1314, 0x0CA280D2]` (own node first)
  (**observed**, [log](evidence/05-light2-log-guest-add.txt)). Device NOC
  node `0x100000005`, same RCAC, no ICAC. The owner phone opened CASE to the
  new device 3 s later without user action.
- **Device node ids continue the home's sequence across commissioners**:
  `…01`–`…04` (owner adds) then `0x100000005` (guest add) (**observed**).
- **Member removal: no Matter operation from either phone** (ACL, fabric,
  window untouched) right after the removal, after both apps restarted and
  after the owner opened/controlled both devices (**observed**,
  [light1](evidence/05-light1-observations-after-removal.jsonl),
  [light2](evidence/05-light2-observations-after-removal.jsonl)).
- **Removed guest's CHIP KVS keeps the home fabric**: at each start its
  controller logs `Fabric index 0x2 was retrieved from storage … FabricId
  0x026607C5, NodeId 0x059E1314`; while not a member it joins index 1 (its
  own home) only and sends no Sigma1 to the home's devices (**observed**,
  [log](evidence/05-guest-logcat-restart-after-removal-thing-matter.txt)).
  The controller starts on the fabric of the **currently selected home**:
  index 1 when the app shows GuestHome, index 2 when it shows TestHome
  ([fabric lines](evidence/05-guest-logcat-fabric-lines.txt)).
- **Re-join: same node id** `0x059E1314` on index 2 (**observed**); no CASE
  from the re-joined guest to any device after two restarts, opening a
  device and a refresh; the app shows them offline (**observed**; cause:
  see open questions).
- **Code, connect gate** ([note](evidence/05-code-matter-connect-gate.md)):
  home load → `g5q#run` → `pdqppqb#initFabric(gid)` (controller from the
  stored FabricInfo `pbpdbqp+gid` if its RCAC is valid, else cloud) →
  `getDevicesFabricNodes` (`device.node.batch.get`, MMKV fallback
  `DEVICE_NODE_<devId>`) → per device `pdqppqb#bdpdqbp(DeviceNodeBean, …)`:
  only `control == true` on the main fabric adds the device to
  `operationalDeviceMap` → `resolveAllDevice` (mDNS) → `connect` →
  `getConnectedDevicePointer` (Sigma1). No role check. This explains why a
  member's app only connects at controller start (session 02 observation)
  and fits the re-joined guest's silence (**inferred**).

## Open questions

- **Why the guest's removal sent no RemoveFabric** while the owner's did
  (session 02). Hypotheses and checks: (1) the `ConnectedNode` key
  (`qbbdpbq.bdpdqbp(controller, nodeId)`) did not match the guest's live
  session (e.g. the guest's controller for fabric `0x026607C5` is at KVS index
  2) — check: guest removes a device while hooked (needs Frida) or owner and
  guest each remove a device with `vdev log` at the same moment of an
  identical app state; (2) the pointer invalidated by `qddqppb()` makes the
  runnable fail silently, and session 02's owner removal took another path —
  checked once: the owner's repeat removal (panel open) **did** send
  RemoveFabric, so this hypothesis is unlikely for the owner path; (3) the device bean was classified
  `isThingMatter()` for the guest (only disconnect) — check: same as (1).
- Whether the NOC chain installed at each controller start is re-issued by
  the cloud (`noc.issue type=2`) or the cached `FABRIC_v2_<gid>`.
- (Settled 07/08, **observed**) The single network ACL write after
  commissioning carries exactly the `acl.sync` answer (CAT + member node
  ids); CAT `0xFD90/0xBCD6` is the `cats` value of `node.alloc` and the CAT
  `needCat:true` puts into a `type=1` NOC (held by no controller seen);
  CAT `0xDC54` is in every home controller NOC, its version encoding the
  role. Whether the code's separate commissioning write
  (`MatterClustersOperate#bdpdqbp(long,ArrayList,…)`) runs at all for
  third-party devices is still **open**: only one network write was seen
  per add.
- When the cloud's ACL subject list changes (guest role change, removal),
  which phone writes it, and when. Session 05: after a removal and a
  re-share, no phone wrote any ACL (owner and guest restarts, owner opening
  the devices). Session 07: the **owner's** app wrote both devices on home
  loads (01:16/01:20) after `acl.sync.list` reported `syncStatus:0`
  (**observed**); why not in 05/06 is open.
- (Settled 07) The re-joined guest's app does not connect because
  `device.node.batch.get` answers `control:false` (**observed**). What
  would turn it true is open.
- What normally triggers a member's controller start / CASE to a new device
  (an app restart did; the device push and opening its page did not).
- Whether the native `ThingMatterCredentials` generators are used anywhere
  (not hooked; Frida by spawn works since 07 but a native hook was not
  set).

## Session 07 addendum (observed, boundary-explore)

- The controller NOC that `m.thing.matter.noc.issue type=2` returns is an
  **X.509 DER** certificate valid for **2 hours** from the request, under
  RCAC `0xCACACACA00000001` with no ICAC; device NOCs (`type=1`) and the
  shared-device chain (`smartlife.m.matter.noc.issue`, with a per-call
  ICAC) are valid 20 years. With a 2-hour controller NOC, a chain cached in
  `FABRIC_v2_<gid>` is expired after 2 h (**inferred**), which fits the
  `Updated fabric` line at every controller start (open question 4; the
  request at start-up was not captured because the hooks start 20 s after
  spawn).
- CATs: home controller NOCs carry `0xDC54` with version `0xE575` (owner,
  Administrator) or `0xE594` (Common Member); `needCat:true` device NOCs
  carry `0xFD90BCD6`, the CAT in every device ACL. Details:
  [boundary.md](boundary.md).
