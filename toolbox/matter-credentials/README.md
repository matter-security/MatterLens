# matter-credentials

`matter-cred`: decode and convert Matter credentials. It wraps the helper
scripts in [`../matter-chip-exp/source/scripts/`](../matter-chip-exp/source/scripts/)
and the `chip-cert` built with chip-exp.

For an agent it turns credential bytes seen in traffic, app storage, Frida
output or `vdev state --certificates` into facts:

```console
matter-cred cert <cert>        # NOC / ICAC / RCAC: CHIP TLV <-> X.509 DER, node id,
                               # fabric id, CATs, RCAC/ICAC ids, public key
matter-cred keypair <key>      # raw key bytes; Matter OperationalKeystore TLV
matter-cred ipk <epoch_key> <fabric_id> <root_public_key>
                               # compressed fabric id and operational IPK
matter-cred csr <b64>          # CSR -> its public key (or keypair -> CSR)
```

Inputs may be base64, hex, a byte-array dump or a file path. The tools only
convert formats and change no state, so every stage may use them; chip-exp
itself (acting as a controller) stays limited to PoC synthesis.

Build chip-exp first (see [`../matter-chip-exp`](../matter-chip-exp/)), then
run `matterlens setup matter-credentials` (a venv with `cryptography` for
`csr`). If the chip-exp build is elsewhere, set it in `toolbox.local.toml`:

```toml
[matter-credentials.paths]
build = "/path/to/build"   # the same build as matter-chip-exp
```
