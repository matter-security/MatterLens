# Scenario: owner adds two devices; owner and guest control them

## Setup

- Session 02 (scenario-explore), 2026-12-11 00:14–00:21 UTC.
- TestHome, owned by the owner account (emulator, uid `az1796938208220Rxxxx`);
  the guest account (Pixel, uid `az1772409059432Cxxxx`) is an
  **Administrator** member. No Matter device in the home at the start.
- Virtual devices `light1` and `light2` (vdev On/Off lights, test vendor
  `0xFFF1`, product `0x8000`), created for this scenario.
- **Observation limits** (see `work/tool-notes.md`):
  - The Tuya app pins its API host (`ThingCertificatePinner`): under HTTP
    Toolkit no `a1.tuyaus.com/api.json` request of the app is captured and the
    home page fails to load. Interception was switched off on both phones for
    the whole scenario, so **there is no record of the cloud requests**.
  - Frida could not be used: the app process is SIGKILLed about 1 s after an
    attach (3 of 4 attempts, on both phones), and a spawned agent disappears
    silently. Cloud request and response contents are therefore unknown.
  - What was observed: the virtual devices (`vdev` log and state), the CHIP SDK
    log the app writes to logcat (tag `thing-matter`, only during controller
    start-up), app storage hashes (MMKV files are encrypted), the UI, mDNS.

## Steps

1. Owner phone: home → **Add Now** → scanner icon → **Album** → QR of `light1`.
   The app shows "Generating Matter credentials…" and a dialog
   **Uncertified Device** ("This device is uncertified and might cause security
   and stability problems") with **Add Anyway** / Cancel
   ([screenshot](../evidence/02-owner-add-uncertified-dialog.png)). Tapped
   **Add Anyway**. Result: "1 device(s) added successfully", **Light123**,
   Living Room ([screenshot](../evidence/02-owner-add-success.png)).
2. Owner phone: **Done** opens the device panel; tapped the switch (On).
3. Guest phone: home → Living Room: Light123 shown **Offline**; its panel shows
   "Device Offline" ([screenshot](../evidence/02-guest-device-offline.png)).
4. Guest phone: force-stop and relaunch the Tuya app (an event, not a wait).
   Light123 is now online; opened it and tapped the switch (Off).
5. Owner phone: `+` → **Scan** → Album → QR of `light2` → Add Anyway.
6. LAN: `dns-sd -B _matter._tcp` for 5 s.

## Observed

### Device side, `light1` ([log](../evidence/02-light1-log-owner-add.txt), [state](../evidence/02-light1-state-after-add.json))

All commissioning commands arrive over one PASE session from the owner
emulator (via the Mac, `192.168.3.103:22028`; port 22028 is the owner
controller's UDP port in its log):

1. Reads (BasicInformation etc.), `ArmFailSafe` 180 s, `SetRegulatoryConfig`,
   two `CertificateChainRequest`s, `AttestationRequest`, `ArmFailSafe`,
   `CSRRequest` (32-byte nonce).
2. `AddTrustedRootCertificate` (253 bytes).
3. **`AddNOC`**: NOC 266 bytes, **ICAC 0 bytes**, **IPK epoch key
   `7468696e67636c6970736d6174746572` = "thingclipsmatter"**,
   **`caseAdminSubject` = node `0x000000000CA280D2`** (the owner phone's
   controller node id, below), `adminVendorId` `0x125D` (4701). The device
   creates ACL entry `[Administer, CASE, subjects=[0x0CA280D2]]`.
4. **`CommissioningComplete`** about 2 s after AddNOC (00:15:50.6 → 00:15:52.6),
   over **CASE** from node `0x0CA280D2` (`fe80::3458:…%en0:22028`), whose CASE
   subject is `node 0x0CA280D2 + CAT 0xDC54 v0xE575`.
5. Subscribe (all attributes / events, max interval 187 s),
   `UpdateFabricLabel("Tuya")`, read `CurrentFabricIndex`.
6. **One ACL write** (whole list) over the same CASE session, 1 s after
   CommissioningComplete:
   `[{privilege 5 Administer, authMode CASE, subjects [CAT 0xFD90 v0xBCD6
   (0xFFFFFFFDFD90BCD6), node 0x0CA280D2, node 0x059E1314], targets null}]`.
   It replaces the AddNOC entry (1 → 1 entries). The phone reads the ACL back.

No other fabric, no group key set, no further ACL write during the session.

### Device side, `light2` ([log](../evidence/02-light2-log-owner-add.txt), [state](../evidence/02-light2-state-after-add.json))

Same sequence: same `caseAdminSubject` `0x0CA280D2`, ICAC empty, same IPK
epoch key, same final ACL (CAT `0xFD90/0xBCD6`, `0x0CA280D2`, `0x059E1314`),
CASE session and subscription from `0x0CA280D2`, label "Tuya".

### Certificates ([light1](../evidence/02-light1-certs-decoded.txt), [light2](../evidence/02-light2-certs-decoded.txt))

| | light1 | light2 |
| --- | --- | --- |
| Device NOC node id | `0x0000000100000001` | `0x0000000100000002` |
| Fabric id | `0x00000000026607C5` (40241093) | same |
| Issuer | RCAC `0xCACACACA00000001` (no ICAC) | same |
| CATs in device NOC | none | none |
| Validity | 2026-12-11 00:15:50 → 2046-12-06 (20 y), notBefore = issuance time | 00:20:17 → 2046-12-06 |
| Public key | `BLTIyrI4…` (device's CSR key) | `BN3Hgpm…` |

RCAC (identical on both devices): subject and issuer `MatterRCACId =
0xCACACACA00000001`, self-signed, P-256 key `BKTck9sQ…WvI=`, valid
**2023-02-21 08:15:55 → 2043-02-16**, SKID `2CE56C7D…E918`. Its validity
start predates this home and run by years.

Operational IPK: the device's `3c0c79d828aa6e2f81b07ef4844e8f04` equals the
derivation from epoch key "thingclipsmatter", fabric id 40241093 and the RCAC
key ([derivation](../evidence/02-ipk-derivation.txt)); compressed fabric id
`0D35F503BCCEADEC`.

### Controllers ([owner log](../evidence/02-owner-logcat-add-thing-matter.txt), [guest log](../evidence/02-guest-logcat-control-thing-matter.txt))

- **Owner phone**, when the scanned code was parsed (00:15:39), started a
  `ChipDeviceController` from its stored fabric table: "Fabric index 0x1 was
  retrieved from storage. Compressed FabricId 0x0D35F503BCCEADEC, FabricId
  0x00000000026607C5, NodeId **0x000000000CA280D2**, VendorId 0x125D"; LKGT
  2026-12-10T23:43:32; "Intermediate CA is not needed"; it then rewrote
  `f/1/n`, deleted `f/1/i`, wrote `f/1/k/0` (IPK) and deleted a stored session
  resumption entry for peer node `0x0000000100000000`; UDP port 22028.
- **Guest phone**, on app restart (00:18:30), started its controller from its
  store with **two fabrics**: index 1 = fabric `0x0000000001E1B4B3`, node
  `0x0000000000010000`; index 2 = **fabric `0x026607C5`, node
  `0x00000000059E1314`** (LKGT 2026-12-10T23:44:12), and also deleted a
  resumption entry for peer `0x0000000100000000` on fabric 2; UDP port 27200.
- Both controllers' CASE subjects on the device carry **CAT `0xDC54` version
  `0xE575`** next to their node id. The device ACL does not list this CAT; it
  lists CAT `0xFD90/0xBCD6` instead. Owner and guest are admitted by their
  node ids, which are listed individually.
- Neither phone's Matter store changed between the session-01 baseline and
  the start of this scenario, so both identities on the home fabric existed
  before this run started (the LKGTs are 11 and 10 minutes before session 01).

### Control

- **Owner** ([log](../evidence/02-light1-log-owner-control.txt)): `OnOff.On`
  over the existing CASE session from `0x0CA280D2` (local, LAN). Success.
- **Guest before app restart**: Light123 "Offline". The guest app had loaded
  the CHIP library at 00:15:55 (3 s after commissioning) but created no
  controller; the device saw no CASE attempt.
- **Guest after app restart** ([log](../evidence/02-light1-log-guest-app-restart.txt),
  [toggle](../evidence/02-light1-log-guest-control.txt)): CASE
  (Sigma1–3 at 00:18:29) from `fe80::e4c8:f5ff:feb0:8cdb%en0:27200` (the
  Pixel's Wi-Fi MAC `00:00:00:00:00:00`) as `node 0x059E1314 + CAT 0xDC54
  v0xE575`, two subscriptions, then `OnOff.Off`: Success. Allowed by the
  `0x059E1314` subject in the ACL.
- After both: the device holds two CASE sessions on fabric 1, one per phone
  ([state](../evidence/02-light1-state-after-control.json)).

### mDNS ([browse](../evidence/02-mdns-matter-browse.txt))

The devices advertise `_matter._tcp` instances
`0D35F503BCCEADEC-0000000100000001` and `…-0000000100000002`: compressed
fabric id and device node id, so anyone on the LAN sees the home's fabric
and the sequential device node ids. (Other instances on the lab LAN are not
part of this testbed.)

### App storage ([add diff](../evidence/02-storage-diff-owner-add.txt), [control diff](../evidence/02-storage-diff-control.txt))

- Owner, after adding: `MatterKeyValueStorageManager<owner uid>` (CHIP KVS) and
  `thing_matter_kv<owner uid>` changed; after control only
  `thing_matter_kv<owner uid>` changed.
- Guest, after the owner's add (guest app open, untouched):
  `thing_matter_kv<guest uid>` changed (no CHIP KVS change). After the guest
  app restart and control: both the guest's CHIP KVS and `thing_matter_kv`
  changed.
- The files are MMKV-encrypted; content not readable without Frida.

## State after

- `light1`, `light2`: one fabric each (index 1, fabric `0x026607C5`, label
  "Tuya", vendor `0x125D`), NOC chain RCAC → NOC, IPK "thingclipsmatter",
  ACL `[Administer/CASE: CAT 0xFD90/0xBCD6, 0x0CA280D2, 0x059E1314]`.
  light1 has CASE sessions from both phones; light2 from the owner.
- No commissioning window open.

## Findings

1. **The owner's phone commissions; the cloud signs the device NOC directly
   under a root, without ICAC.** (**observed** on the device: ICAC 0 bytes,
   NOC issuer = RCAC `0xCACACACA00000001`; that the cloud signs it is
   **code**, `MatterNocChainIssuer`, not seen in traffic.)
2. **`CaseAdminSubject` = the commissioning phone's controller node id**
   `0x0CA280D2`, not a CAT (**observed**; matches **code**).
3. **IPK epoch key is the constant "thingclipsmatter"** on the device for
   this home, as the code says (**observed**). Operational IPK derives from it,
   the fabric id and the root key (**observed**, derivation checked).
4. **CommissioningComplete comes from the owner phone over CASE** ~2 s after
   AddNOC (**observed**).
5. **The ACL is rewritten once after commissioning** by the owner phone: the
   AddNOC entry is replaced by one Administer entry listing a CAT
   (`0xFD90/0xBCD6`), the owner's node id **and the guest's node id**
   (**observed**). The guest's node id was put on the device without the guest
   doing anything, by the owner's phone. Where the list comes from (the
   commissioning write with `node.alloc` CATs, or `acl.sync`) is not
   observable without traffic; the code's commissioning write lists only the
   phone's own node id plus CATs, so the guest's node id points to the
   cloud-provided `acl.sync` list (**inferred**).
6. **Every member's phone controls the device with its own CASE session** on
   the home fabric, its own node id and a common CAT `0xDC54/0xE575`
   (**observed** for owner and Administrator guest). Node ids are not
   sequential across members (`0x0CA280D2`, `0x059E1314`).
7. **Device node ids are sequential per fabric**: `0x100000001`,
   `0x100000002`, after an earlier `0x100000000` that both phones had a
   resumption entry for (**observed**; the earlier device predates this run).
8. **The root is not per home or recent**: RCAC id `0xCACACACA00000001`,
   valid from 2023-02-21, while the home fabric id is `0x026607C5`
   (**observed**). Whether other homes share the RCAC is open.
9. The app warns "Uncertified Device" for the test-vendor device and lets the
   user add it anyway (**observed**).
10. The guest's app did not open CASE to a newly added device until the app
    was restarted (**observed**); while it had no session it showed the
    device as offline.

## Open questions

- Cloud side unobserved (pinning + anti-instrumentation): which APIs ran
  (`node.alloc`, `noc.issue type=1`, `third.device.active`, `acl.sync`,
  `acl.report`), and their bodies.
- Is fabric id `0x026607C5` (40241093) the home's gid? Hypotheses: (a) the
  gid; (b) an independent cloud-assigned id. Check: the gid in any request
  URL (needs traffic) or a screen that shows the home id.
- Is RCAC `0xCACACACA00000001` shared by all Tuya homes (region-wide root)?
  Check: the guest's other fabric `0x01E1B4B3` (its own home?) — commission a
  vdev into the guest's own home and compare the RCAC.
- What is CAT `0xFD90/0xBCD6` (in the ACL, held by no controller seen so far)
  and CAT `0xDC54/0xE575` (held by both controllers, not in the ACL)? Is the
  `0xFD90` CAT the one `node.alloc` returns for the device?
- What made the guest's identity on the home fabric (node `0x059E1314`) exist
  before the run, and when does the cloud include a member's node id in the
  ACL list (before the member's phone ever fetched a NOC?).
- What triggers the guest's controller start in normal use, apart from an app
  restart (push of the new device, opening the device page did not).

## Session 07/08 addendum (settled open questions)

(**observed**, [boundary.md](../boundary.md)): the fabric id `0x026607C5`
is **not** the home gid (32987xxxx); each home has its own root key and
fabric id while every root carries RCAC id `0xCACACACA00000001` (2 homes);
the device ACL equals the `acl.sync` answer; CAT `0xFD90/0xBCD6` is the
`cats` value of `node.alloc` (08), CAT `0xDC54` (version per role) is in
every home controller NOC; `node.alloc` hands out the next id of one
per-home counter on every call. The remaining open questions here (the
cloud calls of this add and their order, what created the guest's identity
before the run, what starts a member's controller other than an app
restart) stay open.
