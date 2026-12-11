# Scenario: Administrator guest removes a device (with a commissioning window open)

## Setup

Session 04, 2026-12-10 18:39–18:43 CST (UTC 00:39–00:43).

- Roles as in [share-over-matter](share-over-matter.md): owner (emulator,
  node `0x0CA280D2`), guest **Administrator** (Pixel, node `0x059E1314`).
- `light2` restarted (uncommissioned) and added by the **owner** (+ → Scan →
  Album → QR → Uncertified Device → Add Anyway), renamed **"LightL2"**,
  Living Room. Result: fabric index 1 `0x026607C5`, node **`0x100000003`**,
  `caseAdminSubject` owner node, NOC 266 bytes, no ICAC; ACL `Administer /
  CASE / [CAT 0xFD90/0xBCD6, 0x0CA280D2, 0x059E1314]`; CASE sessions and
  subscriptions from both phones right after the add (the guest app did not
  need a restart this time)
  ([add log](../evidence/04-light2-log-owner-add.txt),
  [state](../evidence/04-light2-state-after-add.json)).
- Owner then opened **Share via Matter Gateway** on LightL2: owner phone sent
  OpenCommissioningWindow (discriminator 2775, 300 s); window open
  ([log](../evidence/04-light2-log-owner-open-window.txt)).
- Storage snapshots before: [owner](../evidence/04-owner-storage-before-light2.txt),
  [guest](../evidence/04-guest-storage-before-light2.txt).

## Steps

1. Guest: Living Room → LightL2 → settings (pencil) → **Remove Device** →
   sheet **Remove** → "Are you sure you want to disconnect this device?" →
   **Confirm** (owner's window still open).
2. Owner app (on LightL2's share page at the time): dialog "The device has
   been removed" → Confirm.
3. Both apps force-stopped and relaunched.
4. Mac: `chip-tool discover commissionables`.

## Observed

- **Cloud**: not observable; by code the removal is `thing.m.device.reset`
  v3.0 (`devId`), and the RemoveFabric step runs only after it succeeds, on
  conditions ([cloud-api.md](../cloud-api.md), [chip-sdk.md](../chip-sdk.md),
  [code](../evidence/04-code-device-remove-removefabric.java)). The device disappeared from both apps' home
  lists right away ([guest](../evidence/04-guest-after-remove-l2.png),
  [owner dialog](../evidence/04-owner-device-removed-dialog.png),
  [owner after](../evidence/04-owner-living-room-after-guest-remove.png)).
- **Device** (light2):
  - Step 1: **no command at all** — no RemoveFabric, no
    RevokeCommissioning, no ACL write. The only device-side traces are the
    guest's CASE session dropping one subscription (00:41:31) and, at the
    owner's dialog, the owner's session dropping one (00:41:50)
    ([log](../evidence/04-light2-log-guest-remove.txt)).
  - Step 3: after both apps restarted, **neither phone opened a CASE session
    to light2** and nothing was sent
    ([log](../evidence/04-light2-log-apps-restart-after-guest-remove.txt)).
  - Afterwards light2 still holds the Tuya fabric (index 1, node
    `0x100000003`), the same NOC chain and ACL (owner and guest node ids, CAT)
    ([state](../evidence/04-light2-state-after-guest-remove.json),
    [after restarts](../evidence/04-light2-state-after-apps-restart.json)).
  - The **commissioning window the owner opened stayed open** after the
    removal: still `EnhancedWindowOpen` and advertised (`D=2775, CM=2`) two
    minutes later ([discover](../evidence/04-discover-after-guest-remove-l2.txt)).
- Contrast, session 02 ([owner-remove-device](owner-remove-device.md)): the
  **owner's** removal of light2 sent RemoveFabric (own fabric) from the owner
  phone.
- **Control repeat (same session, 00:45–00:47 UTC)**: after `vdev reset`, the
  owner added light2 again (node **`0x100000004`**,
  [log](../evidence/04-light2-log-owner-readd.txt)), opened its panel and
  settings, and removed it the same way (Remove → Confirm). The owner phone
  sent **RemoveFabric(fabricIndex 1)** over its CASE session and the device
  returned to uncommissioned
  ([log](../evidence/04-light2-log-owner-remove.txt),
  [state](../evidence/04-light2-state-after-owner-remove.json)). (The guest
  phone had no session to this device at that moment.)

## State after

light2 after the guest's removal: commissioned, Tuya fabric and ACL
unchanged, no app lists it, no controller connects to it; the window closed
only by its own timeout. After the control repeat: uncommissioned.
Storage: only encrypted MMKV files changed on both phones, consistent with
the app restarts ([diff](../evidence/04-storage-diff-light2.txt)). Between the
guest's removal and the control repeat, light2 was factory-reset with
`vdev reset` (testbed step, not an app action).

## Findings

- **Removal by an Administrator guest deletes the device in the cloud only;
  the device keeps its Tuya fabric and ACL** (**observed**, once). The
  owner's removal sends RemoveFabric (**observed** twice: session 02 and the
  control repeat here), so the difference is not a one-off of the removal
  path. See *Open
  questions* for what decides this.
- **Device deletion does not close an open commissioning window**
  (**observed**, guest removal; for the owner's removal not tested with a
  window open).
- The removed device's ACL still names the owner and guest node ids and the
  home CAT, so the home's controllers keep Administer on it although no app
  shows it (**observed** state; no controller tried to use it).

## Open questions

- What decides whether removal sends RemoveFabric (owner vs member role,
  being the commissioner, the device's `isShare`/admin flag, a cloud response
  field)? Code path in [chip-sdk.md](../chip-sdk.md); a check would be the
  owner removing a device the guest commissioned, or the guest removing a
  device it commissioned itself.
- Whether the owner's removal (which sends RemoveFabric) also revokes an open
  window first.
