# Scenario: guest role change (Administrator → Common Member → Administrator)

## Setup

Session 03, 2026-12-10 18:25–18:31 (device clock UTC 00:25–00:31).

- TestHome, owner account on the emulator (controller node `0x0CA280D2`),
  guest account on the Pixel as **Administrator** (controller node
  `0x059E1314`), both on home fabric `0x026607C5`.
- `light1` ("Light123"), commissioned by the owner in session 02: one fabric
  (index 1, `0x026607C5`, node `0x100000001`), ACL
  `Administer / CASE / [CAT 0xFD90 v0xBCD6, node 0x0CA280D2, node 0x059E1314]`,
  CASE sessions from both phones
  ([state before](../evidence/03-light1-state-before.json)).
- Observation channels: vdev log and state, the apps' CHIP log (logcat tag
  `thing-matter`), storage hashes, UI. No cloud traffic (the app pins its API
  host, and it kills itself when Frida attaches; see the journal).
- Storage snapshots before:
  [owner](../evidence/03-owner-storage-before-rolechange.txt),
  [guest](../evidence/03-guest-storage-before-rolechange.txt).

## Steps

1. Owner: Home Management → TestHome → member "Guest" → Family Role →
   **Common Member**. The dialog has only Administrator and Common Member;
   the change applies at once with no confirmation
   ([screenshot](../evidence/03-owner-role-common-member.png)).
2. Device checked right away (5 s later).
3. Guest (app untouched, still on light1's panel): toggled the switch.
4. Owner: app force-stopped and restarted; opened light1, toggled it, opened
   its settings page.
5. Guest: app force-stopped and restarted; opened light1, toggled it, opened
   its settings page.
6. Owner: role set back to **Administrator**; device checked.
7. Guest: app restarted; opened light1's settings page.

## Observed

- **Cloud**: not observable (see Setup). The owner's member page showed the
  new role immediately in both directions.
- **Device** (light1), all steps:
  - **No ACL write, no fabric change, no commissioning window** at any step:
    the observations since the scenario mark contain no `acl_changed` or
    `fabric_changed` event
    ([observations](../evidence/03-light1-observations-scenario.jsonl)), and
    fabrics, NOC chain, trusted root and ACL are identical before and after
    ([after](../evidence/03-light1-state-after.json)).
  - Step 3: the **Common Member guest's `OnOff.On` was accepted** over its
    existing CASE session (node `0x059E1314` + CAT `0xDC54/0xE575`) — the
    ACL still grants that node Administer
    ([log](../evidence/03-light1-log-guest-cm-toggle.txt)).
  - Step 4: the owner app's restart opened a new CASE session (node
    `0x0CA280D2`) with two subscriptions; opening the device and its
    settings page sent only `OnOff.Off`
    ([restart](../evidence/03-light1-log-owner-app-restart.txt),
    [open device](../evidence/03-light1-log-owner-open-device.txt)).
  - Step 5: the guest app's restart (as Common Member) opened a new CASE
    session with the **same node id `0x059E1314` and the same CAT**, then two
    subscriptions; its toggle was accepted
    ([restart](../evidence/03-light1-log-guest-app-restart-cm.txt),
    [toggle](../evidence/03-light1-log-guest-cm-toggle-after-restart.txt)).
  - Step 6 / 7: restoring Administrator sent nothing to the device; the guest
    app's restart opened a CASE session as before
    ([restore](../evidence/03-light1-log-restore-admin.txt),
    [restart](../evidence/03-light1-log-guest-app-restart-admin.txt)).
- **Apps' CHIP log**: at each controller start, both phones load their fabric
  table from storage, validate the NOC chain and log `Updated fabric at
  index …` with an unchanged node id (owner index 1 `0x0CA280D2`; guest
  index 2 `0x059E1314`, index 1 `0x01E1B4B3`/`0x10000` alongside). The same
  lines appear at every start, including session 02's, so they are not tied
  to the role change
  ([guest](../evidence/03-guest-logcat-thing-matter.txt),
  [owner](../evidence/03-owner-logcat-thing-matter.txt)).
- **Apps' UI**: as Common Member the guest's device settings page lists only
  Device Information, Message notification Settings and Add to Home Screen
  ([screenshot](../evidence/03-guest-cm-device-settings.png)). As
  Administrator (session 02 and again after step 6) it also lists **Share
  Device, Share via Matter Gateway, Matter Service** and **Remove Device**
  ([session 02](../evidence/02-guest-admin-device-settings.png),
  [after restore](../evidence/03-guest-admin-restored-device-settings.png)).
  The guest's panel (switch) is the same in both roles.

## State after

- light1 unchanged: one fabric, same NOC, same RCAC `0xCACACACA00000001`,
  same ACL (owner and guest node ids, CAT `0xFD90/0xBCD6`), sessions from
  both phones.
- Guest is Administrator again (as prepared).
- Storage: on both phones the Matter MMKV files
  (`MatterKeyValueStorageManager<uid>`, `thing_matter_kv<uid>`) were rewritten
  across the scenario, together with most other MMKV files; their content is
  encrypted, so whether anything Matter-related changed cannot be told
  ([owner end](../evidence/03-owner-storage-end.txt),
  [guest end](../evidence/03-guest-storage-end.txt)). The guest's CHIP fabric
  table (from its log) still holds its home-fabric identity.

## Findings

1. **A role change does not touch the device** (**observed**): no ACL write,
   no fabric or certificate change, in either direction, right after the
   change and after app restarts of both phones and opening the device on
   the owner's phone. The guest's node id stays in the device's
   Administer entry while the guest is a Common Member. Matches the code
   reading that no Matter operation follows the member APIs
   (`com.thingclips.sdk.home.o000000O`, see
   [cloud-api.md](../cloud-api.md#endpoints-home-sharing)).
2. **The guest's controller identity does not depend on the role**
   (**observed**): same node id `0x059E1314`, same CAT `0xDC54/0xE575`, same
   fabric, as Administrator and as Common Member, before and after app
   restarts. Whether the NOC bytes were re-issued is not visible (see open
   questions).
3. **A Common Member controls the device over its own CASE session with
   Administer privilege on the device** (**observed**): the role restriction
   ("Use Device") exists in the app's UI only; on the device the guest's
   privilege is the same as before.
4. **The UI withholds the Matter entries from a Common Member**
   (**observed**): Share Device, Share via Matter Gateway, Matter Service and
   Remove Device disappear for that role (boundary candidates, journal).

## Open questions

- Whether the cloud answers `noc.issue type=2` / `acl.sync` /
  `derivation.passcode.get` differently for a Common Member (needs
  requests; blocked on observation).
- Whether the guest's NOC was re-issued at its app restart (new serial /
  validity) or loaded from `FABRIC_v2_<gid>`: the CHIP log shows the same
  lines at every start. Would need the NOC bytes (Frida or decrypted MMKV).
- Whether the cloud's ACL list for the device (`acl.sync`) changed with the
  role (no phone wrote it, so nothing shows on the device).

## Session 07 addendum (cloud answers per role, boundary-explore)

The open questions above about the cloud were settled with in-app requests
([boundary.md](../boundary.md#p1e--p2--p3--p4-as-common-member),
[guest probes](../evidence/07-guest-probes.out)) (**observed**): as Common
Member the guest still gets a home controller NOC (`type=2`, same node
`0x059E1314`, CAT version `0xE594` instead of `0xE575`, 2 h) and the same
`acl.sync` list; it is refused the device NOC (`type=1`), the commissioning
passcode and (08) `node.alloc`. The role change request is
`m.life.group.member.update` v4.0 `{memberId, name, role}` (0 = Common
Member, 1 = Administrator). The `acl.sync` list did not change with the
role (owner and guest nodes in it before and after, 01:28–01:29 in 07).
Whether the guest's NOC was re-issued at its app restarts remains open.
