# matter-virtual-device

Instrumented virtual Matter devices (an On/Off light by default, built on
matter.js 0.18.0) that the vendor apps commission over the LAN like real ones.

For an agent this is the device-side view: what the device actually receives
and ends up with. It shows who sent AddNOC and CommissioningComplete, the
`CaseAdminSubject`, every ACL write, which node and fabric each CASE session
belongs to, and the resulting fabrics, NOC chains and ACL.

`matterlens setup matter-virtual-device` installs matter.js into `.tools/`.
`vdev` is on the agent's `PATH`.

## vdev

```console
vdev create light1 [--product-name "Matter Plug"]   # new instance: port, discriminator, random passcode
vdev start light1          # runs in the background; prints the manual pairing code and QR payload
vdev pairing-code light1
vdev qr light1 --push emulator-5554   # QR code as PNG, copied into the phone's gallery
vdev state light1          # fabrics (with IPKs), NOC chains (nodeId, fabricId, CATs), ACL, sessions, window
vdev mark light1 before owner shares home
vdev log light1 --since-mark --interactions   # readable blocks after the latest mark
vdev log light1 --observations --tail 50      # JSON observation lines
vdev reset light1          # factory reset: forget every fabric
vdev stop light1 | vdev remove light1 | vdev list | vdev path light1
```

Instances live in `workspace/devices/<name>/`, or under `$MATTERLENS_DEVICES_DIR`
(a profile run sets it to its own `devices/`): `instance.json`, `storage/` (Matter state), `device.log`
(appended across starts, with `MARK` lines), `state.json` (what `vdev state`
prints; `--certificates` adds the certificates as base64 CHIP TLV) and
`code/`, the instance's own copy of `src/`. Edit `code/src/` to change one
device's behavior, then `vdev stop` and `vdev start` it; the template is not
affected.

Instances are on the LAN, so phones in the testbed see them. Give concurrent
devices different names; `create` picks a free UDP port (from 5540) and an
unused discriminator (from 3840).

Running the template directly (`./run.sh --port=5541 ...`, options
`--passcode`, `--discriminator`, `--vendorid`, `--productid`, `--uniqueid`,
`--vendorname`, `--productname`, `--productlabel`, `--statefile=<path>`) also
works.

## Observations

Incoming commands and ACL writes are printed as readable blocks containing the
network origin, authenticated node, fabric, subject, session, exchange, and
safe command parameters:

```text
[MATTERLENS] ▶ COMMAND  OperationalCredentials.addNoc
──────────────────────────────────────────────────────────────────────────────
  from      192.0.2.10:5540
  nodeId    0x0000000000000000 (0)
  fabric    <none — PASE / uncommissioned>
  subject   node 0x0000000000000000 (0)
  session 1 exchange 2
  caseAdminSubject  node 0x1234567890ABCDEF (...)
  nocValue          240 bytes
  ipkValue          74656d706f726172792069706b203031 (IPK epoch key)
──────────────────────────────────────────────────────────────────────────────
```

Compact machine-readable state observations are also written as one line:

```text
[MATTERLENS] MATTERLENS_OBSERVATION {"schemaVersion":1,"timestamp":"...","event":"...","data":{...}}
```

The template reports commissioning, operational credential, commissioning
window, ACL, and On/Off commands. It also reports all inbound attribute reads,
attribute writes, event reads, and subscription requests with resolved Matter
paths. Outbound command, read, write, subscribe-handshake, and status responses
use the same readable format with a `◀ RESPONSE` heading. Recurring subscription
reports are intentionally omitted to limit log volume.

Compact observations cover lifecycle, fabric, ACL, commissioning-window,
credential, CASE session, subscription, and On/Off state changes.
Certificate bytes are summarized in the log (`vdev state --certificates` has
them). The IPK a commissioner sends is shown in full, in the log and in
`vdev state`, because where it comes from is part of what is profiled; the
device's own private keys are never written. Other matter.js logs may appear between these records.

This device is for controlled research testbeds and is not a certified Matter
product.
