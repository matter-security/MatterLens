# Matter credentials (matter-cred)

`matter-cred` decodes credentials found in traffic, app storage, Frida output
or `vdev state --certificates`. It only converts formats and changes no
state.

## Use

Inputs may be base64, hex, a byte-array dump or a file path.

```console
matter-cred cert <cert>        # NOC / ICAC / RCAC in CHIP TLV or X.509 DER: both encodings,
                               # node id, fabric id, CATs, RCAC/ICAC ids, public key, validity
matter-cred keypair <key>      # raw private/public key bytes, OperationalKeystore TLV
matter-cred ipk <epoch_key> <fabric_id> <root_public_key>
                               # compressed fabric id and operational IPK
matter-cred csr <csr_b64>      # public key in a CSR (match it to the NOC that came back)
```

For each certificate, establish:

- its kind (RCAC, ICAC, NOC) and issuer chain (which RCAC / ICAC id signed
  it);
- node id, fabric id, CATs (identifier and version), validity;
- whose key it certifies: match its public key with a CSR or key pair you
  captured.

For a CA private key or an epoch key, note who received it.
