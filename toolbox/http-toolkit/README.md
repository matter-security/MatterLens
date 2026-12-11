# http-toolkit

[HTTP Toolkit](https://httptoolkit.com) intercepts HTTPS traffic from the
testbed phones.

For an agent it shows what the vendor app actually sends and receives: cloud
API calls for home sharing, certificate issuance, device binding and control,
with full headers and bodies. Observed requests are also the templates for
trying changed parameters later.

HTTP Toolkit is installed by its desktop app and keeps its server up to date
itself, so it is a `system` tool and its version is not pinned.

## Setup by a human

The agent can start the desktop app (MCP tool `start_httptoolkit`) and read
traffic. The first connection of a phone, which installs HTTP Toolkit's CA
certificate and Android app on it, is done by a person:

1. Open HTTP Toolkit on the Mac.
2. Choose **Android Device via ADB** and pick the owner phone (e.g. the AVD
   `matterlens-owner`); then again for the guest phone (e.g. `Pixel 8 Pro`).
   On rooted phones and emulators HTTP Toolkit installs its CA certificate as a
   system certificate and starts a VPN in its Android app.

Both phones are then intercepted at the same time. After that, `bin/intercept`
switches one phone on or off from the command line, the way the UI does it
(agents use it, e.g. when interception keeps a vendor app from working):

```console
intercept status <serial>
intercept off <serial> --reason "device pages need the OCF cloud"
intercept on <serial>
```

`on` reads the running proxy's port and certificate fingerprint from HTTP
Toolkit (which must be running), sets up the adb reverse tunnel and sends the
Android app's `ACTIVATE` intent; `off` sends `DEACTIVATE`. Both wait for the
result and fail if the phone is not as asked. During a profile run every
switch is appended to the session's `interception.jsonl`. After a phone
reboots or HTTP Toolkit restarts, `intercept on` reconnects it.
`matterlens preflight <vendor> --fix` (which `matterlens profile` runs)
opens HTTP Toolkit if it is closed and runs `intercept on` for a phone that is
not intercepted. It also checks that HTTP Toolkit's CA is a system certificate
on each phone; if it is not (e.g. after a reboot), a person reconnects that
phone in HTTP Toolkit's UI.

If HTTP Toolkit is closed while a phone's VPN is still up, that phone keeps
"connected" Wi-Fi (and even answers ping) but every TCP connection fails.
`intercept on` (or HTTP Toolkit's UI) reconnects it; `intercept off` drops it.

## Telling the two phones apart

The MCP tools do not say which phone a request came from (the event's
`source` is just its User-Agent). The agent attributes traffic by combining:

- **Account**: requests carry the signed-in account (e.g. Xiaomi Home's
  `cUserId` cookie), and the owner and guest use different accounts. For
  profiling this is usually the split that matters.
- **Device model**: many requests name the phone, in the User-Agent or another
  header (`sdk_gphone64_arm64` for the emulator, `husky` / `Pixel 8 Pro` for a
  Pixel 8 Pro). Filter with e.g. `contains(husky)`.
- **Timing**, when attribution must be certain: clear the captured events
  (`events_clear`), act on one phone only, then read the new events.

Captured traffic contains session tokens of the test accounts; keep run
records private.
