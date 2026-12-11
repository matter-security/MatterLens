# frida

[Frida](https://frida.re) 17.7.3 for hooking app code at run time: the CLI
tools on the Mac (`frida`, `frida-ps`, `frida-trace`, ...; frida-tools 14.6.0,
the last release that accepts Frida 17.7.3) and `frida-server` for the phones.
Client and server must be the same Frida version.

For an agent it reveals what traffic interception cannot: values before they
are encrypted or signed, keys and certificates handled inside the app, and the
arguments of Matter SDK calls. It also gets past certificate pinning when
HTTP Toolkit alone cannot see the traffic.

`matterlens setup frida` installs the tools and downloads
`frida-server-17.7.3-android-arm64` from Frida's release (checksum pinned)
into `.tools/frida/17.7.3/`. The server is not committed to the repository: at
about 50 MB it would bloat every clone, and the pinned download is identical.
The arm64 build serves physical phones and the arm64 emulator images used on
Apple Silicon alike.

Run it on a testbed phone (root via `adb root` on emulator images that allow
it, otherwise `su`, e.g. Magisk):

```console
toolbox/frida/bin/frida-server-ctl start <adb-serial>
toolbox/frida/bin/frida-server-ctl status <adb-serial>
toolbox/frida/bin/frida-server-ctl stop <adb-serial>
```

It is copied to `/data/local/tmp/frida-server-17.7.3` and does not survive a
reboot.

## Choosing a phone

Always name the phone with `-D <adb-serial>` (the serials of the owner and
guest phones are in the testbed file):

```console
frida-ps -D emulator-5554 -a
frida -D 0123456789ABCDEF -f com.example.app -l hook.js
```

Do not use `-U`: Frida counts emulators as USB devices too, so with two
phones connected it picks whichever it lists first. `frida-ls-devices` shows
every device with its ID. `matterlens preflight <vendor> --fix` starts it when it is missing.
The tools and `frida-server-ctl` are on the agent's `PATH`.
