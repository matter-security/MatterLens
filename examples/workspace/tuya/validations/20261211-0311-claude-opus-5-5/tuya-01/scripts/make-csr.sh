#!/bin/sh
# Host: make the guest side's own P-256 key pair and a PKCS#10 CSR for it (trace step AppGenerateKey).
cd "$(dirname "$0")"
openssl ecparam -name prime256v1 -genkey -noout -out guest-host-key.pem
openssl req -new -key guest-host-key.pem -subj "/O=CSR" -outform DER -out guest-host.csr.der
base64 -i guest-host.csr.der | tr -d '\n' > guest-host.csr.b64
echo "CSR (put into g-noc1-ownernode-needcat.json post.pubKey):"; cat guest-host.csr.b64; echo
