# chip-exp

`chip-tool` extended to act as a Matter controller with credentials you
obtained (a NOC chain with its operational key, or an ICAC with its key),
instead of minting its own fabric. It is how you find out what such
credentials let a controller do to a device: open a CASE session, read and
write attributes, commission a device. Only the validation stage has it.

It takes every `chip-tool` command (see `chip-tool.md`) plus
`--credentials <manifest.json>`. `chip-cert` is on `PATH` as well.

## Manifests

A manifest is JSON with every value as standard padded Base64. Build it from
what you captured (traffic, app storage, Frida output) with `matter-cred`
(`credentials.md`): certificates may be Matter TLV or X.509 DER, keys are raw
(public: 65-byte uncompressed P-256 point, private: 32-byte scalar). Keep
manifests in the finding's `scripts/` (they are testbed credentials).

**NOC mode**: act as one existing controller.

```json
{"mode": "noc", "rcac": "<b64>", "icac": "<b64>", "noc": "<b64>",
 "operational_public_key": "<b64>", "operational_private_key": "<b64>",
 "epoch_ipk": "<b64 16 bytes>"}
```

Leave out `icac` when the NOC is signed by the RCAC directly. The public key
must match the NOC. Use `operational_ipk` instead of `epoch_ipk` when only
the derived key is known (`matter-cred ipk` derives it). No CA key: it can
control devices already on the fabric, not commission or issue NOCs.

**ICAC mode**: act as a CA of an existing fabric.

```json
{"mode": "icac", "rcac": "<b64>", "icac": "<b64>",
 "icac_public_key": "<b64>", "icac_private_key": "<b64>",
 "fabric_id": "0x...", "controller_nodeid": "0x...",
 "controller_cat": ["0xFFFFFFFD00010001"], "epoch_ipk": "<b64>"}
```

chip-exp issues its own controller NOC with that node id and CATs (empty
list: none), and NOCs for devices it commissions. Commissioning needs the
epoch IPK.

## Use

Always give a storage directory of your own per identity, e.g.
`--storage-directory work/chip-exp-<finding>-<identity>`; a new identity
needs a new directory.

```console
chip-exp onoff read on-off <node-id> 1 --credentials scripts/guest-noc.json \
        --storage-directory work/chip-exp-guest
        # opens CASE as that controller and reads; the device must be on the fabric
chip-exp onoff toggle <node-id> 1 --credentials ... --storage-directory ...
chip-exp accesscontrol read acl <node-id> 0 --credentials ... --storage-directory ...
chip-exp accesscontrol write acl '[{"fabricIndex": 1, "privilege": 5, "authMode": 2,
        "subjects": [<node id or CAT subject>], "targets": null}, ...]' <node-id> 0 \
        --credentials ... --storage-directory ...
        # writes the whole list for the controller's fabric: read it first, keep the
        # existing entries, and needs Administer
chip-exp operationalcredentials read fabrics <node-id> 0 --fabric-filtered 0 \
        --credentials ... --storage-directory ...
chip-exp pairing code <node-id> <pairing-code> --credentials scripts/guest-icac.json \
        --target-cat 0xFFFFFFFD00030001 --storage-directory ...
        # ICAC mode: commission a device into the fabric with a NOC it issues
chip-exp pairing issue-noc-chain <nocsr-elements-hex> <node-id> --credentials ... \
        --target-cat ... --storage-directory ...
        # ICAC mode: sign a NOC for a captured NOCSR
```

`<node-id>` is the device's node id on that fabric: `vdev state <name>` lists
each fabric's node id and root public key; `matter-cred cert` on the NOC tells
which fabric the manifest belongs to.

## Showing the result

The device's record is the evidence, not chip-exp's output: `vdev mark`
before, then `vdev log <name> --since-mark --interactions` and `vdev state`
show the CASE session (peer node id, fabric), the command or ACL write and
its result.
