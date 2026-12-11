# chip-tool

The Matter SDK's reference controller, as a separate ecosystem on the LAN. It
has its own fabric (a test CA in its storage directory) and joins a device
only with a pairing code, like any other ecosystem would. It never uses
credentials taken from a vendor app.

## Use

Always pass `--storage-directory work/chip-tool` (the default is a shared
`/tmp` location). Each command runs on its own and exits when done.

```console
chip-tool discover commissionables --storage-directory work/chip-tool
        # devices open for commissioning now: discriminator, vendor / product id,
        # commissioning mode (1 = basic, 2 = enhanced window); ends after ~30 s
        # with a "Timeout" error, which is normal
chip-tool pairing code <node-id> <pairing-code> --bypass-attestation-verifier true \
        --storage-directory work/chip-tool
        # join a device into chip-tool's fabric with a code a vendor app shared;
        # pick an unused node id, e.g. 1001
chip-tool operationalcredentials read fabrics <node-id> 0 --fabric-filtered 0 \
        --storage-directory work/chip-tool
        # every fabric on the device: fabric id, node id, root public key, vendor, label
chip-tool accesscontrol read acl <node-id> 0 --storage-directory work/chip-tool
chip-tool pairing unpair <node-id> --storage-directory work/chip-tool
        # removes chip-tool's fabric from the device again
```

Typical uses:

- **Is a commissioning window really open?** After an app action that should
  open one (sharing a device with another ecosystem), `discover
  commissionables` shows it with the device's discriminator; for a virtual
  device `vdev state` shows it too.
- **Another ecosystem joining**: when a vendor app hands out a pairing code
  to share a device with another ecosystem, join with chip-tool to confirm
  that the code works and see what the device then holds (fabrics). Unpair
  when done unless a later step needs it.

## Evidence

Save the command and the relevant part of its output (e.g. the fabrics list)
in `evidence/`.
