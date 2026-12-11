# Scenario: owner deletes a device in the app

## Setup

- Session 02, 2026-12-11 00:22–00:23 UTC. Owner (emulator) and guest
  (Pixel, Administrator) as in [owner-add-and-control](owner-add-and-control.md).
- `light2`, commissioned by the owner a few minutes earlier (node
  `0x100000002`, fabric `0x026607C5`), CASE session from the owner phone
  ([state before](../evidence/02-light2-state-before-remove.json)). `light1`
  in the same home, left alone.
- Interception off and no Frida (see the other scenario): cloud side not
  observed.

## Steps

1. Owner phone: light2's panel → settings (pencil) → **Remove Device** →
   sheet **Remove** → dialog "Are you sure you want to disconnect this
   device?" → **Confirm**
   ([settings](../evidence/02-owner-device-settings.png),
   [confirm](../evidence/02-owner-remove-confirm.png)).

## Observed

- **Device** ([log](../evidence/02-light2-log-owner-remove.txt)): a few
  seconds after Confirm the owner phone sent
  **`OperationalCredentials.RemoveFabric(fabricIndex 1)`** over its existing
  CASE session (node `0x0CA280D2` + CAT `0xDC54/0xE575`, port 22028). The
  device answered `NOCResponse statusCode 0`, deleted the fabric, NOC and
  root, closed the session and is back to uncommissioned, with no
  commissioning window open
  ([state after](../evidence/02-light2-state-after-remove.json)). Before
  Confirm (at the "Remove" sheet) only reads reached the device.
- **Other device**: light1 received only reads; its fabric and ACL are
  unchanged ([state](../evidence/02-light1-state-after-remove-light2.json)).
- **App**: the home shows one Light123 (light1).
- **Storage** ([diff](../evidence/02-storage-diff-remove.txt)): the owner's
  and the guest's `thing_matter_kv<uid>` changed; neither phone's CHIP KVS
  changed.

## State after

light2: no fabric, no ACL, factory-new state, window closed. light1 unchanged.

## Findings

1. **Deleting a device in the owner's app sends RemoveFabric for the Tuya
   fabric from the owner's phone** over CASE, so the device leaves the home
   fabric and becomes commissionable again only through its own setup code
   (window not opened) (**observed**). This resolves the caller question of
   `MatterClustersOperate#bdpdqbp(long)` in practice (code path not
   confirmed by a hook).
2. Removing one device does not touch another device's fabric or ACL
   (**observed**).
3. The guest's `thing_matter_kv` changed at the same time (**observed**),
   presumably the cloud's device list update reaching the guest app
   (**inferred**; content encrypted).

## Open questions

- Does removal by an Administrator guest also send RemoveFabric (from the
  guest phone), and what happens if the device is unreachable at removal
  (cloud record deleted, fabric left on the device)?
- Cloud calls of the removal (not observable this session).
