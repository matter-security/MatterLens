# Frida

Hooks app code at run time: values before they are encrypted or signed, keys
and certificates handled inside the app, arguments of Matter SDK calls.
frida-server runs on both phones; the client tools are on `PATH`.

## Use

Always name the phone by adb serial with `-D`.

```console
adb -s <serial> shell ps -A -o PID,NAME | awk '$2=="<package>"'   # the app's main PID
frida -D <serial> -p <pid> -l hook.js -q -t 60 -o work/<file>.out
                                                # attach, record 60 s into a file, detach
frida -D <serial> -f <package> -l hook.js -q -t 60 -o work/<file>.out
                                                # spawn the app with hooks from the start
frida-trace -D <serial> -n <process> -j '*!*Matter*'   # trace Java methods by pattern
frida-server-ctl status <serial>                # start | stop, if it is not running
```

To make the app send a request (one the UI does not offer, or with changed
parameters), see `frida-invoke.md`.

Typical uses:

- **Plaintext of protected requests**: hook the app's encrypt / decrypt or
  request-signing methods found in the code; log arguments and return
  values.
- **Credentials handed to the CHIP SDK**: hook the NOC chain issuer callback
  and the methods that pass NOC / ICAC / RCAC / IPK / CSR byte arrays; print
  them as base64 and decode them with `matter-cred`.
- **Key generation**: hook `KeyPairGenerator`, `KeyStore` and the SDK's
  keypair delegate to see where controller keys live.
- **Native code**: `Module.findExportByName` / `Interceptor.attach` on
  functions of the CHIP library when the logic is not in Java.

## Evidence

Keep every script whose output a document cites in `evidence/` with its
output next to it (e.g. `evidence/05-hook-noc.js` and
`evidence/05-hook-noc.out`); scratch scripts and failed attempts stay in
`work/`.
