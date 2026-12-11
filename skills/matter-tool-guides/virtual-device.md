# Virtual devices (vdev)

Instrumented Matter devices (an On/Off light by default) on the LAN, which
the apps add like real devices. They record what the device side receives and
ends up with: who commissioned it, its fabrics, certificates, ACL and
sessions.

## Use

```console
vdev create light1 [--product-name "Matter Plug"]   # new instance: free port, discriminator, passcode
vdev start light1                 # runs in the background; prints the manual pairing code
vdev pairing-code light1
vdev qr light1 --push <serial>    # its QR code into that phone's gallery
vdev qr light1 --output <file>    # the QR code as a PNG file
vdev state light1                 # fabrics (with IPKs), NOC chains (node id, fabric id, CATs),
                                  # ACL, sessions, commissioning window
vdev state light1 --certificates  # adds the certificates as base64 CHIP TLV (for matter-cred)
vdev mark light1 <label>          # marker line in the device log
vdev log light1 --since-mark --interactions   # readable blocks since the latest mark
                                  # (--label <label>: since that mark instead)
vdev log light1 --observations --tail 50      # JSON lines: fabric / ACL / session / window changes
vdev reset light1                 # factory reset (forget every fabric)
vdev stop light1 | vdev remove light1 | vdev list | vdev path light1
```

Give each device its own name. Your devices belong to this run only.
A device keeps its fabrics across `stop`/`start`; `reset` is the factory
reset. When the run stops, MatterLens stops its devices, and when the run
continues it starts them again and says so. `vdev mark` before an action
and `vdev log --since-mark` after it give exactly what that action did.
`qr` and `pairing-code` need the device running.

## Adding a device to an app

1. Scan its QR code the way a user would, from a picture: `vdev qr <name>
   --push <serial>` puts it into that phone's gallery
   (`/sdcard/Pictures/matter-<name>.png`); open the app's scanner and pick the
   picture with its gallery / album option. A camera cannot be pointed at a
   code, and an app's camera scanner may crash on the emulator.
2. If the scanner has no gallery option, enter the manual pairing code
   (`vdev pairing-code <name>`). The vendor notes say where the app's code
   entry is; it is often hidden behind the scanner.
3. If neither works (the app scans only with the camera, or adding keeps
   failing after a few attempts), let a person do it. Prepare everything you
   want to observe first (device log mark, storage snapshot, traffic), then
   call `ask_human` (kind `action`) with the device name, the QR code file,
   the pairing code, and which phone and app path to use. Afterwards record
   that a person did the UI part.

## Reading the record

- **AddNOC** block in the log: who sent it (address, PASE session),
  `caseAdminSubject` (a node id or a CAT), the NOC's size, and the IPK epoch
  key it carries. `vdev state` decodes the resulting NOC chain and shows each
  fabric's IPK (epoch and operational).
- **ACL WRITE** blocks: every ACL change, who made it, over which session
  (PASE or CASE, which fabric), and the full new ACL.
- **CommissioningComplete**: who sent it and over which session; compare its
  time with AddNOC's.
- **Sessions**: `vdev state` and the log's `session.opened` observations show
  which node id and fabric holds a CASE session, i.e. who controls the device
  day to day (phone or hub).
- `--observations` (JSON: `session.opened` with the peer node id,
  `fabric_changed`, `acl_changed`) is the quickest way to prove that
  something did or did not happen.
