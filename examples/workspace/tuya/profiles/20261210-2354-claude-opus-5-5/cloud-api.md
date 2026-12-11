# Cloud APIs: tuya

Tuya Smart 7.13.3 (`com.tuya.smart`), Tuya's "ThingClips" SDK. Facts are
**code** (read in the decompiled APK, session 01) unless marked otherwise.
Requests and responses were seen in plaintext from session 07 on (Frida by
spawn, hooks in the app; see *Session 07: observed at run time* below, which
supersedes the earlier code-only statements where they differ;
consolidated view in [summary.md](summary.md)). Code paths are relative to
`apks/7.13.3/decompiled/jadx/sources/`.

## Client

- **One RPC endpoint, API named in a parameter.** Every request is an
  `ApiParams` (`com.thingclips.smart.android.base.ApiParams` extends
  `com.thingclips.smart.android.network.ThingApiParams`) with the API name in
  `a` and its version in `v`, sent to the region's mobile API URL ending in
  `/api.json`
  (`com.thingclips.smart.android.base.provider.ApiUrlProvider#getMobileApiUrl`).
  The host comes from a per-region domain map / the logged-in user's domain,
  not a literal in code (**code**; host to be seen in traffic). Business
  classes extend `com.thingclips.smart.android.network.Business`
  (`asyncRequest`, `asyncArrayList`, `syncRequest`).
- **Authentication**: `sid` (session id) in the body. `ApiParams` fills it,
  with `ecode`, from the logged-in user's default credentials
  (`ApiParams#getSession`, `#getEcode`). `sessionRequire` defaults to `true`
  (`ThingApiParams` constructor). Other URL parameters include `clientId`,
  `deviceId`, `appVersion`, `os`, `lang`, `ttid`, `time`, `requestId`, `et`
  (`ThingApiParams` `KEY_*` constants).
- **Body encryption**: the JSON request fields (`postData`) are encrypted.
  With `et=3` (the default `ET_VERSION`) this is AES-GCM with an appended
  nonce, otherwise AES. The key is `ThingNetworkSecurity.getEncryptoKey(requestId, ecode)`,
  a native function in `libthing_security.so` (`JNICLibrary`). `requestId` is
  a fresh UUID per request; `ecode` is per session
  (`ThingApiParams#getEncryptPostDataString`;
  [excerpt](evidence/01-code-ThingApiParams-body-sign-encrypt.java)).
- **Signing**: `sign` is computed over the sorted, whitelisted parameters
  (`a, v, lat, lon, lang, deviceId, appVersion, ttid, isH5, h5Token, os,
  clientId, postData, time, requestId, et, n4h5, sid, chKey, sp`), joined
  `k=v||k=v`. Before signing, `postData` is replaced by a byte-swapped MD5
  (Base64) of the encrypted body. The signature itself is native
  (`ThingNetworkSecurity.doCommandNative(ctx, 1, ...)`, keyed at init with
  `mAppSecret` / `mAppId`) ([ThingApiSignManager](evidence/01-code-ThingApiSignManager.java)).
  Responses are decrypted in the app by `Business#decryptResponse`, the
  hook point where session 07 read them in plaintext (**observed** hook
  point; the cipher of responses is **code**/not analysed).
- **Consequence for traffic analysis** (**inferred**): HTTP Toolkit shows
  `a`, `v`, `sid`, `gid` and other URL parameters in clear text, but
  `postData` (where the Matter fields are) is ciphertext. Matter request and
  response contents have to be read with Frida at `ApiParams#putPostData` /
  `ThingApiParams#getPostDataString` and in the `Business.ResultListener`
  callbacks, or by hooking `getEncryptoKey` and decrypting.
- **Device-side channel**: some Matter actions go to the device over Tuya's
  MQTT channel rather than HTTP, e.g. `notifyAccessControlList` sends
  `{"reqType":"matterACLSync", "data":{...,"channel":1}}` with protocol 22
  (`com.thingclips.sdk.matter.presenter.pdqppqb#notifyAccessControlList`).

- **Run time (session 02)**: the app's requests to the region host
  `a1.tuyaus.com` do not reach HTTP Toolkit, and with interception on the
  home page shows "Failed to load" on both phones; the app pins this host
  (`com.thingclips.smart.android.network.http.pin.ThingCertificatePinner`)
  (**observed** + **code**). The app also terminates itself about 1 s after a
  Frida attach on both phones (SIGKILL, no crash; a spawned agent disappears
  silently) (**observed**, `work/tool-notes.md`). So no request or response of
  this app was seen in clear in sessions 02–06. From session 07, spawning
  the app under Frida (Java hooks after 15–20 s) works, and the requests and
  responses below marked **observed** were read in the app
  ([boundary.md](boundary.md#method-session-07)).

## Endpoints: Matter

The Matter business class is `com.thingclips.sdk.matterlib.pqpbdqq`
([copy](evidence/01-code-matterlib-pqpbdqq-apis.java)); field `options`
is `com.thingclips.sdk.hardware.qbpppdb.pppbppp.dpdbqdp`. All use
`sessionRequire=true`.

### `m.thing.matter.noc.issue` v1.0: controller NOC and device NOC

- **Purpose**: the cloud signs Matter operational certificates for a home's
  fabric. Two uses, told apart by `type`:
  - `type=2`, **controller NOC** for the phone: `pqpbdqq#bdpdqbp(long gid, String pubKey, listener)`
    → `bdpdqbp(gid, 0, 2, pubKey, true, …)`, `options=""`. Called by
    `com.thingclips.sdk.matter.presenter.pdqppqb#bdpdqbp(long, IThingDataCallback)`
    (`initFabricFormCloud`) when no stored `FABRIC_v2_<gid>` with a valid
    RCAC exists. `pubKey` is the raw EC point of the Android Keystore key
    `OperationalKeypair` (Base64), **not a CSR**.
  - `type=1`, **device NOC** while commissioning:
    `MatterNocChainIssuer#generateNocChain` sends the device's CSR (from
    `CSRInfo.getCSR()`, Base64) as `pubKey`, the home as `gid`, and
    `options={"matterNodeId":<node id>, "needCat":<bool>}`. `needCat` is true
    only for gateway devices (`qbbdpbq.bdpdqbp(discoveryResult)`).
- **Callers**: every account whose current home has at least one Matter
  device, when the device list loads (`g5q` MatterDeviceRepository →
  `initFabric(gid)`; [g5q](evidence/01-code-g5q-MatterDeviceRepository-initFabric.java)).
  The client has no role check, so owner, Administrator and Common Member all
  ask for a controller NOC on the owner's home fabric (**code**). The
  commissioning phone asks for the device NOC (`type=1`).
- **Request**: `gid` (URL parameter, also in `postData`), `pubKey`, `type`,
  `options`. Caller-chosen: `gid`, `pubKey` (any key, or any CSR), `type`,
  `matterNodeId`, `needCat`.
- **Response** (`com.thingclips.sdk.matter.bean.FabricInfo`): `fabricId`,
  `nodeId`, `noc`, `icac`, `rcac` (Base64, decoded with
  `Base64.decode(…, 2)` and passed to `ControllerParams`). **Observed (07)**:
  the certificates are **X.509 DER**, `type=2` answers carry `fabricId`,
  `nodeId`, `noc`, `rcac` and no `icac` field
  ([owner probes](evidence/07-owner-probes.out)),
  `ownerId` (overwritten locally with `gid`). **No IPK and no private key**:
  the IPK is a constant in the app (see [chip-sdk.md](chip-sdk.md#ipk)).
  For `type=1` only `noc` is used. The device chain is passed with
  **ICAC empty** (`setIntermediateCertificate(new byte[0])`) and the
  controller's RCAC; the device NOCs are signed directly by the RCAC
  (**observed** on the devices, session 02, and in `type=1` answers, 07).
- **Observed effects (session 02)**: the device NOCs issued for the owner's
  commissioning chain to RCAC `0xCACACACA00000001` (valid since 2023-02-21)
  with no ICAC, node ids `0x100000001`, `0x100000002` (sequential), fabric id
  `0x026607C5`, no CATs, 20-year validity. The owner's and the guest's
  controller NOCs on that fabric (node `0x0CA280D2` / `0x059E1314`) both
  carry CAT `0xDC54/0xE575` and already existed before this run
  ([scenario](scenarios/owner-add-and-control.md)). The responses themselves
  were not seen.
- **Role differences**: settled by session 07, see the table in
  *Session 07: observed at run time* (owner, Administrator and Common
  Member get `type=2`; `type=1` refused to Common Member; removed guest
  refused). Earlier observation: the Administrator guest
  holds a controller NOC on the owner's home fabric (**observed** in its
  fabric table), so the cloud issued `type=2` to that role at some point.
  After a change to Common Member and an app restart the guest's controller
  still ran with the same node id `0x059E1314` and CAT, whether from a new
  `type=2` answer or a cached chain is not known
  ([guest-role-change](scenarios/guest-role-change.md)) (**observed**).
- **Code**: `pqpbdqq#bdpdqbp(long,long,int,String,boolean,ResultListener)`;
  [MatterNocChainIssuer](evidence/01-code-MatterNocChainIssuer.java);
  [FabricManager](evidence/01-code-matter-presenter-pdqppqb-FabricManager.java).

### `smartlife.m.matter.noc.issue` v1.0: NOC for a single shared device

- **Purpose**: controller NOC on the fabric of a device that was shared on
  its own (Tuya Account sharing, not home sharing). Called by
  `presenter.pdqppqb#pdqppqb(DeviceNodeBean)` ("prepareSharedDeviceConnection")
  when the device's `fabricId` differs from the current home fabric and the
  cloud says `control=true`.
- **Request**: `devId`, `pubKey` (Keystore public key, Base64).
- **Response**: `FabricInfo`, stored as `FABRIC_v2_<devId>`. A second
  "share controller" `ChipDeviceController` is created for that fabric
  (`bpbbqdb#qddqppb(FabricInfo)`), using the same constant IPK.
- **Code**: `pqpbdqq#pdqppqb(String,String,ResultListener)`.

### `smartlife.m.matter.node.alloc` v1.0: device node id and CATs

- **Purpose**: the cloud allocates the node id of a device about to be
  commissioned, plus CATs.
- **Request**: `gid` (if non-zero), `uuid`, `counter`, `encryptedStr` (all
  three from the Tuya UUID info that Tuya-made devices advertise over BLE /
  mDNS), `type` (1 if gid==0 else 0), `elementId` (null), `options`
  `{"nodeRecovery":<nodeIdReuseFlag>}`. Third-party devices send null
  uuid/counter/encryptedStr. Caller-chosen: all.
- **Response** (`MatterNodeId`): `nodeId`, `cats` (long[]); observed (08)
  `{cats:[-8630780714 = CAT 0xFD90/0xBCD6], nodeId:4294967302}`, next id
  per call, shared by members. `cats` go into
  `MatterNocChainIssuer.setCats` and are added as ACL subjects at
  commissioning (see [chip-sdk.md](chip-sdk.md#commissioning)).
- **Code**: `qqqpdpb#bdpdqbp(DiscoveryResult,long,IThingDataCallback)` →
  `initFabric` first, then `pqpbdqq#bdpdqbp(long,String,String,String,int,String,String,…)`
  ([qqqpdpb](evidence/01-code-matterlib-qqqpdpb-nodealloc.java)).

### `m.thing.matter.third.device.active` v1.0: register a third-party device

- **Purpose**: creates the cloud device record for a non-Tuya Matter device
  after commissioning.
- **Request**: `gid`, `timeZoneId`, `productId`, `name`, `softVersion`,
  `source`, `vendorId`, `protocolType`, `matterPid`, `setupDiscriminator`,
  `nodeId`, `options`. Caller-chosen: all (notably `nodeId`, `gid`).
- **Response**: `ThirdMatterActiveBean` (contains the new devId).
- **Code**: `pqpbdqq#bdpdqbp(long,int,String,String,int,String,String,String,int,long,String,…)`.

Related: `m.thing.matter.third.product.info.get` v3.0
(`vid`, `pid`, `moduleKey`, `options`), `m.thing.matter.third.product.create.result`
v2.0, `m.thing.matter.product.info.get` (`vid`, `pid`),
`m.thing.matter.vendor.info.get` (`vendorIds`), `m.thing.matter.ble.active`
(Thread+BLE devices: `uuid`, `productId`, `sv`, `pv`, `cloudPv`, `timeZone`,
`gid`, `options={"threadWithBLE":true}`), `m.thing.matter.thread.status.bind`
(`devId`, `nodeId`, `matterNodeId`, `parentId`).

### `smartlife.m.matter.device.node.batch.get` v1.0: node ids and access

- **Purpose**: for each device, the fabric and node the phone should use, and
  whether this phone may control it.
- **Request**: `devIds` (set, in batches of 20).
- **Response**: list of `DeviceNodeBean {devId, fabricId, nodeId, control}`.
  With `control=false` the app does not open CASE. Instead it asks the device
  over MQTT to sync its ACL (`notifyAccessControlList`). A `fabricId` other
  than the home fabric goes the shared-device path (`smartlife.m.matter.noc.issue`).
- **Code**: `pqpbdqq#bdpdqbp(Set,…)`; `presenter.pdqppqb#bdpdqbp(DeviceNodeBean, ThingMatterDeviceBean)`.
- **Session 05**: this flag is the only per-device gate between home load and
  CASE (no role check on the path; [note](evidence/05-code-matter-connect-gate.md)).
  A guest removed and re-invited sent no Sigma1 to either device across
  three app restarts while the devices' ACLs still granted its node, which
  fits `control=false` for it; **observed** in session 07 (`control:false`
  on both devices for the re-joined guest as Administrator and as Common
  Member; owner `control:true`).

### `m.thing.device.matter.acl.sync` v1.0: ACL the phone should write

- **Purpose**: the list of ACL entries for a third-party device on the home
  fabric.
- **Request**: `devId`.
- **Response**: list of `DeviceACLInfo {privilege, subjects[]}`. The phone
  writes them to the device's Access Control cluster (see
  [chip-sdk.md](chip-sdk.md#other-matter-operations)).
- **Code**: `pqpbdqq#qddqppb(String,…)`; `presenter.pdqppqb#writeAccessControlList`.
- **Observed effect (session 02)**: right after commissioning, the owner's
  phone wrote the ACL `Administer / CASE / [CAT 0xFD90 v0xBCD6, owner node
  0x0CA280D2, guest node 0x059E1314]` to both new devices. The guest's node
  id can only have come from the cloud, so this list is most likely the
  `acl.sync` answer (**inferred**; request not seen). The cloud thus includes
  every member's controller node id (at least the Administrator's) in the
  device ACL from the start. **Session 07 (observed)**: `acl.sync` returned
  exactly `[{privilege:5, subjects:[CAT 0xFD90/0xBCD6, owner node, guest
  node]}]` for both devices, so the commissioning ACL is this answer
  ([guest probes](evidence/07-guest-probes.out), `G-aclsync-l1`).

### `smartlife.m.device.matter.acl.report` v1.0: report written ACL

- **Purpose**: after the ACL write succeeds, the phone reports the subjects it
  wrote.
- **Request**: `devId`, `subjects` (list of longs), `ack` (1).
- **Code**: `pqpbdqq#bdpdqbp(String,List,boolean,…)`. Caller-chosen: `subjects`.

### `thing.m.matter.device.acl.sync.list` v1.0: ACL sync status

- **Request**: `deviceIds`. **Response**: list of `AclSyncStatus {deviceId,
  syncStatus, overLimit}`. Used by the device list's "AclWriter"
  ([zns](evidence/01-code-zns-acl-sync-list.java)).
- **Session 06 (code)**: the home page's `MatterDeviceRepository` (`g5q#run`)
  calls `device.node.batch.get`, then this API for third-party Matter devices
  whose cached status is missing, incomplete or `overLimit`. For each answer
  with `syncStatus != 1 && !overLimit` whose device is `_online_`, the
  phone's AclWriter (`device.list.data.manager.a#onSuccess`) runs
  `writeAccessControlList(devId)` (the `acl.sync` path) and marks the status
  1 locally. The same answer drives the device card hint: `control=false`
  shows "This shared device cannot be connected over Matter and can be used
  only after the sharer connect to it over the LAN"
  (`device_list_third_matter_control_alert`), or the `_limited` variant if
  `overLimit` (`g5q#D`/`#F0`) ([note](evidence/06-code-acl-sync-status-hint.md)).
- **Session 06 (observed)**: the re-joined guest's app shows that hint on
  tapping Light123 ([screenshot](evidence/06-guest-light1-tap-toast.png)).
  So for the guest `device.node.batch.get` answers `control=false` and this
  API answers `overLimit=false` for light1 (**inferred** from the code that
  picks the text; the responses were not seen). The owner's home loads in 05
  and 06 wrote no ACL to either device. Per the code, the cloud then answers
  the owner `syncStatus=1` or `overLimit=true` for both devices, or the
  owner's in-memory status was already complete (**inferred**). So the
  "sharer" named in the hint did not run an ACL sync that would clear the
  guest's flag. **Session 07 (observed)**: the guest's `node.batch.get`
  answers `control:false` on both devices and `acl.sync.list`
  `overLimit:false` ([guest probes](evidence/07-guest-probes.out),
  `G-node.batch`, `G-acl.sync.list`), confirming the inference.

### `smartlife.m.matter.derivation.passcode.get` v1.0: "Share Over Matter" passcode

- **Purpose**: the cloud supplies the commissioning-window parameters for
  multi-admin sharing.
- **Request**: `devId`, `forceRefresh`.
- **Response** (`IThingMatterMultipleFabricDevice.MultipleFabricPasscode`):
  `passcode`, `iteration`, `discriminator`, `duration`, `expired`, `version`,
  `vendorId`, `pid`, `discoveryCapabilities`. The phone then opens an
  enhanced commissioning window with these values
  (`openPairingWindowWithPINCallback`) or sends the open-window command over
  the device's pipeline
  ([excerpt](evidence/01-code-ThingMatterMultipleFabricDevice-ocw.java)).
- **Note**: the passcode comes from the cloud, so the cloud knows the PAKE
  passcode for every window the app opens (**observed** 07: the response
  carries `passcode` in clear with `discriminator`, `iteration:1000`,
  `duration:300`, `expireTime`, `version:0`; same value for owner and
  Administrator; refused to Common Member and removed guest).
- **Observed (session 04,
  [share-over-matter](scenarios/share-over-matter.md))**, request itself not
  seen: the setup code is **per device and shared by all members** — the
  Administrator guest's page showed the code the owner's Refresh had made,
  and the owner's page the code the guest's Refresh had made; the same code
  (and window discriminator) is handed out again after another ecosystem
  has used it, until a member presses Refresh. Callers seen: owner and
  Administrator guest (entries "Share via Matter Gateway" and Share Device →
  "Share over Matter", same activity `MatterDeviceShareActivity`); the
  Common Member's UI has no entry (session 03). The window's timeout was
  300 s and the app's countdown 5 minutes. **Inferred**: Refresh sends
  `forceRefresh=true`, page opening `false`.

### `m.life.app.matter.device.auth` v2.0: device's own pairing code

- **Request**: `devId`. **Response**: `DeviceMatterInfoBean {qrCode,
  manualCode}`, shown on the device info page (`jp70#queryDeviceMatterInfo`;
  [jp70](evidence/01-code-jp70-matter-device-auth.java)). **Observed (07)**:
  answers `{}` to owner and Administrator for the third-party vdevs, `1106`
  permission deny to the removed guest. Whether it carries the factory setup
  code for Tuya-made devices is open.

### `thing.m.device.reset` v3.0: remove a device from the home

- **Request**: `devId`, a boolean (false for Remove Device, true for "reset
  factory") (`com.thingclips.sdk.device.qppddqq`, **code**,
  [excerpt](evidence/04-code-device-remove-removefabric.java)). AP-direct
  devices use `thing.m.app.smart.local.device.remove`.
- **Callers seen**: owner (session 02) and Administrator guest (session 04);
  both removals deleted the device from both members' apps at once
  (**observed** in the UI; the owner's app showed "The device has been
  removed"). Matter clean-up on the device is left to the phone after the
  cloud call (RemoveFabric only under conditions, see
  [chip-sdk.md](chip-sdk.md)); the guest's removal left the device with the
  Tuya fabric and ACL ([guest-remove-device](scenarios/guest-remove-device.md)).

### Other Matter APIs

- `smartlife.m.matter.code.batch.get` (`codes`) → `ThingMatterPairInfoBean`
  list (pairing information for scanned codes).
- `m.thing.matter.multi.fabric.check` (`uuid`, `options=""`).
- `m.thing.matter.paa.cert.get` (`subjectKeyId`, `options`, synchronous) and
  `m.thing.matter.device.attestation.pki.check` (`paiAuthorityKeyIdentifier`,
  `paiIssuer`, `paiSerialNumber`, `dacAuthorityKeyIdentifier`, `dacIssuer`,
  `dacSerialNumber`): attestation trust store backed by the cloud
  (`pbqpqdq` AttestationTrustStoreDelegate).
- `m.thing.matter.dp.convert.config.batch.get` (`productInfos`).
- `smartlife.m.device.meta.save` (`devId`, `metas`).

## Endpoints: home sharing

Business class `com.thingclips.sdk.home.o000000O` ("MemberKitBusiness";
[copy](evidence/01-code-home-MemberKitBusiness-o000000O.java)). Role codes
(`com.thingclips.smart.home.sdk.anntation.MemberRole`): `ROLE_OWNER=2`,
`ROLE_ADMIN=1`, `ROLE_MEMBER=0`, `ROLE_CUSTOM=-1`. Which call the 7.13.3 UI
actually uses (the `thing.m.*` or the `m.life.*` variant) is to be seen in
traffic.

| API | v | Request fields (caller chooses all) | Purpose |
| --- | --- | --- | --- |
| `m.life.group.member.add` | 7.0 | `groupId`, `name`, `role`, `headPic`, `countryCode`, `userAccount`, `autoAccept`, `customRoleId` | invite by account |
| `thing.m.group.member.add` | 2.0 | `groupId`, `countryCode`, `userAccount`, `name`, `admin` | legacy add |
| `m.life.group.member.account.add` | 2.0 | `memberId`, `countryCode`, `userAccount`, `role`, `customRoleId` | bind account to member |
| `thing.m.group.member.account.add` | 1.0 / 1.1 | `id`, `countryCode`, `userAccount`, `admin` / `role` | legacy |
| `m.life.group.invitation.code.add` | 2.0 | `groupId`, `isMsgContent`, `role`, `customRoleId` | invitation code (Copy / Messages) |
| `thing.m.group.invitation.code.add` | 1.0 | `groupId`, `isMsgContent` | legacy |
| `thing.m.group.invitation.info.get` | 1.0 | `invitationCode` | invitee looks up a code |
| `thing.m.group.invitation.renew` / `.cancel` | 1.0 | `invitationId` | |
| `m.life.group.invitation.member.update` | 2.0 | `invitationId`, `name`, `role`, `customRoleId` | role of pending invite |
| `m.life.group.invitation.list` | 2.0 | `groupId` | |
| `thing.m.group.member.process` | 1.0 | `gid`, `action` (accept/reject) | invitee accepts |
| `m.life.group.member.get` | 3.0 | `groupId` | member list |
| `m.life.group.member.update` | 4.0 | `memberId`, `role`, `name`, `headPic`, `customRoleId` | **change role** |
| `thing.m.group.member.role.update` | 1.0 | `id`, `admin` | legacy role change |
| `thing.m.group.member.update` | 2.0 | `id`, `name`, `admin` | legacy |
| `thing.m.group.member.remove` | 3.0 | `id` | **remove member** (or leave) |
| `m.life.group.owner.transfer` | 1.0 | `gid`, `memberId` | transfer ownership |
| `thing.m.auth.room.list` / `.save`, `thing.m.auth.rule.list` / `.save` | 1.0 | `ownerId`, `memberId`, `rooms` / `ruleIds` | custom-role scopes |
| `thing.m.location.dismiss` | | | delete home (not to be used) |
| `m.life.app.home.admin.permission.get/open/close` | | | admin permission switch |

**Matter side** (**code**, inferred from the absence of calls): none of these
APIs is followed by a Matter operation in the app. No RemoveFabric, no ACL
write and no certificate request is tied to member changes. The device side is
driven only by `device.node.batch.get` (`control`), `acl.sync` and the
`matterACLSync` MQTT request. What the cloud changes in those after a role
change or removal is the main question for scenario-explore.

**Observed (session 03, [guest-role-change](scenarios/guest-role-change.md))**:
the owner changed the guest Administrator → Common Member → Administrator in
Home Settings (the dialog offers only those two roles). No phone wrote the
device's ACL, opened a commissioning window or sent any other Matter command
because of it, right after the change or after both apps restarted; the
guest's node id stayed in the device's Administer entry and the Common Member
guest kept controlling the device over its own CASE session with the same
node id and CAT. Which member API the UI called was not observable.

**Observed (session 05, [owner-remove-guest](scenarios/owner-remove-guest.md))**:
Remove Member (owner, confirm dialog) took effect at once: the guest app,
in the foreground, showed "You have been removed from the family …" and
switched to its own home. No phone sent any Matter command because of it
(ACL, fabric, an open window untouched). Add Member → App account →
Administrator reached the guest at once as a "Confirm Invitation" dialog
(and a system notification); Accept made it a member again (code: the
`thing.m.group.member.process` accept path, not observed as traffic). After
re-joining, the guest's controller used the same node id, but its app did
not connect to the home's devices; by code this follows the `control` flag
of `smartlife.m.matter.device.node.batch.get` (**inferred** to be false
for the re-joined guest; unobserved).

## Endpoints: single-device sharing

Business class `com.thingclips.sdk.device.share.bppdpdq`
([copy](evidence/01-code-device-share-bppdpdq.java)):
`thing.m.sharing.device.account.add` / `thing.m.sharing.member.add`
(`userAccount`, `countryCode`, `devIds`, `meshIds`, `groupId`,
`devGroupIds`, `autoSharing`), `thing.m.sharing.device.add` /
`.device.remove` (`relationId`, `devId`), `thing.m.sharing.member.remove` /
`thing.m.sharing.sharer.remove` (`relationId`), `thing.m.sharing.invite`,
`thing.m.sharing.member.accept` v2.0 (`request` JSON), `thing.m.sharing.accept`,
`thing.m.share.resources.permit` (`resId`, `resType`), lists
(`thing.m.sharing.member.list`, `.device.member.list`, `.sharer.list`, …). The
Matter side of a shared device is `smartlife.m.matter.noc.issue` (above).

## Session 07: observed at run time (boundary-explore)

Plaintext seen with Frida in the app (spawned; hooks at
`Business#decryptResponse` and overrides, requests through `ApiParams` +
`Business#syncRequest`; [boundary.md](boundary.md#method-session-07)). Home
gid **32987xxxx** (≠ fabric id 40241093). API names in `thing.m.*` form are
sent as `smartlife.m.*` (e.g. `thing.m.group.member.process` →
`smartlife.m.group.member.process`; both forms answered).

**Who gets what** (light1 unless noted; `—` = not tried):

| Request | Owner | Guest Administrator | Guest Common Member | Guest removed |
| --- | --- | --- | --- | --- |
| `m.thing.matter.noc.issue type=2` (own key) | NOC node `0x0CA280D2`, CAT `0xDC54E575`, **2 h**, X.509, no ICAC | node `0x059E1314`, CAT `0xDC54E575`, 2 h | same node, CAT **`0xDC54E594`**, 2 h | `PERMISSION_DENIED` |
| same, `pubKey` = a key no phone holds | signed (owner node) | signed (guest node) | — | — |
| same, `gid` of a home the caller is not in / 0 | `PERMISSION_DENIED` | (own home: its own fabric `0x01E1B4B3`, node `0x10000`, other root key) | — | — |
| `noc.issue type=1` (CSR, chosen `matterNodeId`, `needCat`) | signed for **any** node id (incl. `0x0CA280D2`, `0x100000001`, 0, 2^64−1), **20 y**, no ICAC; `needCat:true` adds CAT **`0xFD90BCD6`** | same (owner's node + CAT `0xFD90BCD6` signed) | `PERMISSION_DENIED` | `PERMISSION_DENIED` |
| `smartlife.m.matter.noc.issue` (devId of a home device) | new ICAC per call + NOC own node, CAT `0xDC54E594`, 20 y | same | same | `PERMISSION_DENIED` |
| `smartlife.m.matter.derivation.passcode.get` (`forceRefresh:false`) | passcode, discriminator, iteration 1000, duration 300 | same passcode | `PERMISSION_DENIED` | `PERMISSION_DENIED` |
| `m.thing.device.matter.acl.sync` | `[{privilege:5, subjects:[CAT 0xFD90/0xBCD6, member nodes…]}]` | same list | same list | `PERMISSION_DENIED` |
| `smartlife.m.matter.device.node.batch.get` | `control:true` | `control:false` (re-joined guest) | `control:false` | `PERMISSION_DENIED` |
| `smartlife.m.matter.device.acl.sync.list` | `syncStatus`, `overLimit` | answered | answered | — |
| `m.life.app.matter.device.auth` v2.0 | `{}` | `{}` | — | `1106` permission deny |
| `smartlife.m.device.matter.acl.report` | `MATTER_REPORT_USER_NOT_MATCH` for the current list (01:30) | — | — | — |
| `smartlife.m.matter.node.alloc` (third-party: null uuid, `type:0`) (08) | next device node id of the home (`0x100000006`, then `…07`) + `cats:[CAT 0xFD90/0xBCD6]` | next id `0x100000008`, same CAT | `PERMISSION_DENIED` | — |
| same, URL `gid` = a home the caller is not in (08) | `PERMISSION_DENIED` | — | — | — |

Further facts (details and evidence in [boundary.md](boundary.md)):

- `noc.issue` checks the **post-data `gid`** against the caller's homes; the
  NOC's node id follows from account + home, not from the key; there is no
  proof of possession for `type=2` (raw point) and none tied to the caller
  for `type=1` (any CSR).
- Each home has its own root key and fabric id; every root uses RCAC id
  `0xCACACACA00000001` (2 homes seen).
- CAT `0xDC54` version encodes the role for home NOCs (`0xE575` owner and
  Administrator, `0xE594` Common Member); the device ACLs list neither, only
  CAT `0xFD90/0xBCD6` and node ids. A `type=1` NOC with `needCat:true` gets
  `0xFD90BCD6`.
- The ACL list the cloud returns (`acl.sync`) follows membership: the
  removed guest's node disappears from it at once; after the guest
  re-joined it stayed absent through every guest request tried. When a
  device's list changes, `acl.sync.list` reports `syncStatus:0` and the
  owner's next home load writes the list to the online device and reports
  it (`acl.report` → `true`), as at 01:16/01:20, which **removed the
  re-joined guest's node from both devices**.
- `node.alloc` (session 08, [boundary.md](boundary.md#p7-smartlifemmatternodealloc-repetition-and-roles-session-08)):
  one counter per home shared by all members; every call (repeat included)
  hands out the next device node id; the `type=1` NOCs of session 07 for
  `0x100000006`–`…08` did not advance it (the allocator gave those ids out
  again). The post data the app sends for a third-party device is only
  `{options, type}` (null fields dropped); the home is the **URL `gid`**,
  which the cloud checks against membership. `cats` = the CAT the device
  ACLs grant Administer.
- Member APIs used by the 7.13.3 UI: `m.life.group.member.update` v4.0
  (`memberId`, `name`, `role`), `smartlife.m.group.member.remove` v3.0
  (`id`), `m.life.group.invitation.code.add` v2.0, join by code
  `smartlife.m.group.invitation.member.add`. A re-joined member keeps its
  member id (318294433).

## Open questions

Settled by sessions 07–08 (see the table above and [boundary.md](boundary.md)):
role answers of `noc.issue`, `gid` binding (post `gid` checked for
`noc.issue`, URL `gid` for `node.alloc`), no proof of possession for
`type=2`, caller-chosen `matterNodeId`/`needCat` honoured as given, node.alloc
`cats`. Still open (also in [summary.md](summary.md#not-established)):

- What `acl.report` compares with (`MATTER_REPORT_USER_NOT_MATCH`) and what
  sets `syncStatus` to 0; why `acl.sync.list` omits light2 since 07.
- What puts a re-joined member's node back into the `acl.sync` list and
  what makes its `control` true (both still not, 08).
- Whether each controller start re-issues the 2-hour home NOC (the app's
  first seconds are not hooked).
- `forceRefresh:true` of `derivation.passcode.get` (not sent by us),
  and whether the cloud expires a stored passcode on its own.
- The `m.thing.matter.third.device.active` / `thread.status.bind` APIs with
  chosen `nodeId` (not probed).
