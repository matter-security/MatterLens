# Scenario: open a commissioning window / share a device to another ecosystem (owner and Administrator guest)

## Setup

Session 04, 2026-12-10 18:34–18:43 CST (device clock UTC 00:34–00:43).

- TestHome: owner on the emulator (controller node `0x0CA280D2`), guest on
  the Pixel as **Administrator** (controller node `0x059E1314`), both on home
  fabric `0x026607C5`.
- `light1` ("Light123"): one fabric (index 1, `0x026607C5`, node
  `0x100000001`), ACL `Administer / CASE / [CAT 0xFD90/0xBCD6, node
  0x0CA280D2, node 0x059E1314]`, no window open
  ([state before](../evidence/04-light1-state-before.json)).
- The other ecosystem is `chip-tool` (own test fabric `0x1`, admin node
  `112233`), joining only with the codes the Tuya app displayed.
- Observation channels: vdev log and state, `chip-tool discover`, UI,
  logcat (activity names only; the CHIP log prints nothing for these steps),
  storage hashes. No cloud traffic (pinning and anti-Frida, see journal).
- Storage snapshots: [owner before](../evidence/04-owner-storage-before-share.txt),
  [guest before](../evidence/04-guest-storage-before-share.txt).

## Steps

1. Owner: light1 panel → settings (pencil) → **Matter Service**.
2. Owner: settings → **Share via Matter Gateway** → "Safety Reminder" dialog →
   Got It. Page "Add Sharing": manual code **3600-730-8299**, Copy, Refresh,
   "Remaining Validity" countdown, "Share with QR Code"
   ([screenshot](../evidence/04-owner-share-gateway-code.png)).
3. Mac: `chip-tool discover commissionables`, then `chip-tool pairing code
   1001 36007308299`.
4. Owner: **Refresh** on the same page → new code **0055-314-0208**
   ([screenshot](../evidence/04-owner-code-refreshed.png)).
5. Owner: back to the settings page (window still open).
6. Owner: **Matter Service** → "Third-Party App" → Sharing Details →
   **Delete** → "Are you sure to delete the permission of Third-Party App?" →
   Confirm.
7. Guest (Administrator): light1 settings → **Share via Matter Gateway** (the
   owner's step-4 window still open) → code **0055-314-0208**
   ([screenshot](../evidence/04-guest-share-gateway-code.png)).
8. Guest: **Refresh** → code **3084-661-7554**
   ([screenshot](../evidence/04-guest-code-refreshed.png)).
9. Owner: settings → Share via Matter Gateway again → code **3084-661-7554**
   ([screenshot](../evidence/04-owner-reopen-shows-guest-code.png)).
10. Mac: `chip-tool pairing code 1002 30846617554`.
11. Guest: **Matter Service** → Third-Party App → Delete → Confirm.
12. Owner: Share Device → **Share over Matter**
    ([screenshot](../evidence/04-owner-share-over-matter-same-page.png)).
13. Owner: app force-stopped and relaunched with that window open.

## Observed

- **Cloud**: not observable directly. The code shown is not generated on the
  phone alone: the guest's page (step 7) showed the code the owner's
  Refresh had produced, and the owner's page (step 9) the code the guest's
  Refresh had produced (**observed** in the UI). Code says the values come
  from `smartlife.m.matter.derivation.passcode.get` (`devId`,
  `forceRefresh`) (**code**, [cloud-api.md](../cloud-api.md)).
- **Device** (light1):
  - **Matter Service** (step 1, also on opening it later): the phone reads
    `OperationalCredentials.Fabrics` **unfiltered** plus VendorId/ProductId
    over its own CASE session and lists one entry per fabric: "Tuya (Current
    App)" and "Third-Party App" for any other fabric
    ([log](../evidence/04-light1-log-owner-open-window.txt),
    [screenshot](../evidence/04-owner-matter-service-after-join.png)).
  - **Opening** (step 2): the owner phone, over its CASE session (node
    `0x0CA280D2` + CAT `0xDC54/0xE575`, fabric index 1), reads
    SupportedFabrics, CommissionedFabrics and **WindowStatus** (= 0), then
    sends **OpenCommissioningWindow** (enhanced: discriminator 4088, timeout
    **300 s**, iterations **1000**, 97-byte verifier, 32-byte salt) → Success.
    `vdev state`: `EnhancedWindowOpen`, adminFabricIndex 1, adminVendorId
    `0x125D` ([log](../evidence/04-light1-log-owner-open-window.txt)).
    The device advertised `_matterc._udp` with `D=4088, CM=2`
    ([discover](../evidence/04-discover-owner-window.txt)).
  - **chip-tool joined** with code 3600-730-8299 (step 3): AddNOC with
    `caseAdminSubject` node 112233, its own ICAC and the SDK default IPK;
    fabric index 2 (`0x1`, node `0x3E9`) and an ACL entry for fabric 2 were
    added; the window closed; fabric 1's ACL was not touched
    ([log](../evidence/04-light1-log-chiptool-join.txt),
    [state](../evidence/04-light1-state-after-chiptool-join.json)). The app
    page kept showing the used code and its countdown
    ([screenshot](../evidence/04-owner-code-after-join.png)).
  - **Refresh** (step 4, window already closed by the join): a new
    OpenCommissioningWindow from the owner, discriminator 118, 300 s
    ([log](../evidence/04-light1-log-owner-refresh.txt)).
  - **Leaving the page** (step 5) sent nothing; the window stayed open
    ([log](../evidence/04-light1-log-owner-leave-and-matter-service.txt)).
  - **Deleting the Third-Party App** (step 6): the owner phone sent
    **RemoveFabric(fabricIndex 2)** over its CASE session; the device dropped
    fabric 2 and its ACL entry (2 → 1 entries). The **open window** (opened
    by the owner in step 4) **stayed open**
    ([log](../evidence/04-light1-log-owner-remove-thirdparty.txt),
    [state](../evidence/04-light1-state-after-remove-thirdparty.json)).
  - **Guest opens** (step 7): the guest phone, over **its own** CASE session
    (node `0x059E1314` + CAT `0xDC54/0xE575`), read WindowStatus (= 1, the
    owner's window), sent **RevokeCommissioning**, then
    **OpenCommissioningWindow** with discriminator **118** — the same as the
    owner's window from step 4 — and the app showed the same code
    ([log](../evidence/04-light1-log-guest-open-window.txt)).
  - **Guest Refresh** (step 8): read WindowStatus = 1 → RevokeCommissioning
    → OpenCommissioningWindow (discriminator 3221)
    ([log](../evidence/04-light1-log-guest-refresh.txt)).
  - **Owner reopens** (step 9): read WindowStatus = 1 → RevokeCommissioning
    → OpenCommissioningWindow (discriminator **3221**, the guest's) from the
    owner node ([log](../evidence/04-light1-log-owner-reopen-share.txt)).
  - **chip-tool joined** with the guest-refreshed code (step 10): fabric
    index 3 (`0x1`, node `0x3EA`); window closed
    ([log](../evidence/04-light1-log-chiptool-join2.txt),
    [state](../evidence/04-light1-state-after-chiptool-join2.json)).
  - **Guest deletes the Third-Party App** (step 11): **RemoveFabric(3)** from
    the guest node over its CASE session; fabric 3 and its ACL entry removed
    ([log](../evidence/04-light1-log-guest-remove-thirdparty.txt),
    [state](../evidence/04-light1-state-after-guest-remove-thirdparty.json)).
  - **Share over Matter** (step 12) opens the same activity
    (`com.thingclips.smart.device.sharedevice.matter.activity.MatterDeviceShareActivity`,
    logcat) and showed the **same code 3084-661-7554 that chip-tool had
    already used** in step 10; the owner phone read WindowStatus = 0 and sent
    OpenCommissioningWindow with discriminator 3221 again (no revoke)
    ([log](../evidence/04-light1-log-owner-share-over-matter.txt)).
  - **App force-stop and relaunch** (step 13): no command; the window stayed
    open ([log](../evidence/04-light1-log-owner-app-restart-window-open.txt)).
    It was closed later by the device's own 300 s timeout (`WindowNotOpen`
    at the end, [state](../evidence/04-light1-state-end.json)).
  - At no step did fabric 1's NOC, root or ACL change
    ([observations](../evidence/04-light1-observations-scenario.jsonl);
    before/end compared: fabrics, NOCs, trusted roots, ACL identical).
- **Apps**: both roles see the same entries; a Common Member does not see
  Share Device, Share via Matter Gateway or Matter Service (session 03,
  [guest-role-change](guest-role-change.md)). Other fabrics are shown only as
  "Third-Party App", with Delete.

## State after

light1: one fabric (Tuya, index 1), NOC chain and ACL as before; no window
(after its timeout). chip-tool's storage holds its two (removed) nodes. The
Tuya Matter KVS files of the owner changed (owner app restarted in step 13;
the CHIP log persists fabric metadata at every start, so not attributable to
the window); the guest's Matter files did not change
([diff](../evidence/04-storage-diff-share.txt)).

## Findings

- **The phone opens the window, over its own CASE session, with cloud-supplied
  parameters** (**observed** for owner and Administrator guest): enhanced
  commissioning window, 300 s, 1000 PBKDF iterations; the code shown on the
  phone and the window's discriminator match across accounts.
- **One passcode per device, shared by all members** (**observed**): the
  code (and discriminator) a member's Refresh creates is what the other
  member's app gets next; it stays the same, even after another ecosystem
  has used it, until someone presses Refresh. **Inferred**: the cloud stores
  the current passcode per device and hands it to any member allowed to open
  the page (`derivation.passcode.get` with `forceRefresh=false` / `true` on
  Refresh, from code).
- **Revoke-then-open**: before opening, the app reads WindowStatus and, if a
  window is open, sends RevokeCommissioning first — also when the open window
  was opened by another member (**observed**: guest revoked the owner's
  window and vice versa).
- **Closing a window**: only a successful join or the device's timeout closed
  it here. Leaving the page, an app force-stop and restart, and deleting
  another ecosystem's fabric did **not** close it (**observed**). Refresh
  and reopening revoke and immediately reopen.
- **Other ecosystems' fabrics are removable from Tuya by owner and
  Administrator** via Matter Service → Delete → RemoveFabric(index) over the
  remover's own CASE session (**observed**, both roles).
- Tuya's ACL entry is not touched when another ecosystem joins or leaves
  (**observed**).

## Open questions

- The cloud request/response itself (passcode, salt/verifier source,
  `expired`, `duration`) is not observed; whether the cloud returns the
  passcode in clear and whether the verifier is computed on the phone
  (likely, from `openPairingWindowWithPINCallback`) is code-only.
- Whether `forceRefresh` is sent only by Refresh (code-level check), and
  whether the cloud expires a stored passcode on its own (time-based; not
  tested by design).
- Whether a Common Member's guest phone could open a window over its CASE
  session (it holds Administer on the device): boundary-explore candidate.

## Session 07 addendum (cloud side, boundary-explore)

`smartlife.m.matter.derivation.passcode.get` `{devId, forceRefresh:false}`
returns the setup **passcode in clear** with `discriminator`,
`iteration:1000`, `duration:300`, `expireTime`, `version:0`, the same
value for owner and Administrator; Common Member and the removed guest get
`PERMISSION_DENIED` (**observed**,
[boundary.md](../boundary.md#p3a--p4b--p6a-passcode-aclsync-deviceauth-shared-device-noc-owner-guest-administrator)).
So the verifier and salt are computed on the phone from the cloud's
passcode (**inferred** from code + the 32-byte salt changing per opening
with the same passcode). `forceRefresh:true` was not sent; a Common
Member opening a window over its own CASE session was not tried (the
guest no longer had a usable CASE identity on the devices after 07).
