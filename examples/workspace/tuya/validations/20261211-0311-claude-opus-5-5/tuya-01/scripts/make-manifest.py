#!/usr/bin/env python3
# Host: build the chip-exp NOC-mode manifest from the cloud's noc.issue answer (a frida output file with the "<< {...}" line
# or a JSON file holding the answer) and guest-host-key.pem.  usage: make-manifest.py <answer-file> [out.json]
import json, base64, subprocess, sys, os
here = os.path.dirname(os.path.abspath(__file__))
txt = open(sys.argv[1]).read()
line = next((l[3:] for l in txt.splitlines() if l.startswith("<< ") and '"noc"' in l), txt)
r = json.loads(line)["result"]
der = subprocess.run(["openssl", "ec", "-in", os.path.join(here, "guest-host-key.pem"), "-outform", "DER"], capture_output=True, check=True).stdout
priv = der[7:39]; i = der.find(b"\x03\x42\x00\x04"); pub = der[i+3:i+3+65]
m = {"mode": "noc", "rcac": r["rcac"], "noc": r["noc"],
     "operational_public_key": base64.b64encode(pub).decode(),
     "operational_private_key": base64.b64encode(priv).decode(),
     "epoch_ipk": base64.b64encode(b"thingclipsmatter").decode()}
out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(here, "guest-owner-node-noc.json")
json.dump(m, open(out, "w"), indent=1); print("wrote", out)
