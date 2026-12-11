# Testbed state: tuya

<!-- Drafted by Claude on 2026-12-10 from what a person reported and a look at
both apps. Keep this true before each new profile run: MatterLens copies it
into the run as testbed-initial.md. -->

## Accounts and phones

| Role | Phone | Account | Region |
| --- | --- | --- | --- |
| owner | Android emulator, AVD `matterlens-owner` (`emulator-5554`) | Tuya account "Owner"; learn the id from the traffic | US |
| guest | Pixel 8 Pro (`PIXEL-SERIAL`), rooted | Tuya account "Guest"; learn the id from the traffic | US |

Both run Tuya Smart (`com.tuya.smart`) 7.13.3, signed in.

## Home

- Home: "TestHome", owned by the owner account, with rooms including
  "Living Room" and "Study Room". No hub: Tuya needs none for Matter devices.

## Sharing

- The owner shared the **whole home** TestHome with the guest as
  **Administrator**, accepted: the guest's app opens on TestHome.
- No single device is shared.

## Matter devices in the home

- None.

## Leftovers and quirks

- With HTTP Toolkit intercepting, both apps' home page shows "Failed to load.
  Please try again later."; without interception it loads (seen on the guest
  phone, 2026-12-10).
- The Pixel also has Smart Life (`com.tuya.smartlife`) and
  `com.otherapp.tuya.smart` installed. Neither is under test; leave them
  alone.
