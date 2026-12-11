# App storage and native libraries

Plain adb and shell commands; no special tool. App storage shows what Matter
material (fabric table, NOCs, keys, IPKs) the app keeps on the phone, and
native libraries show what the CHIP SDK and vendor code hard-code.

## Root shell

App storage is readable only as root.

- Emulator: `adb -s <serial> root`, after which `adb -s <serial> shell <cmd>`
  runs as root.
- Physical phone (Magisk): `adb -s <serial> shell "su -c '<cmd>'"`.

Check with `id -u` (0 is root).

## App data

Look on the phone first, and copy off only what you need as evidence.

- Where: `/data/data/<package>/` (`shared_prefs/`, `databases/`, `files/`)
  and `/data/user_de/0/<package>/`.
- What to look for: the CHIP SDK's key-value store, usually
  `shared_prefs/chip.platform.KeyValueStore*.xml` (base64 values: fabric
  table, NOCs, keys); `chip.platform.ConfigurationManager.xml`; vendor files
  or databases named after Matter, fabrics or certificates.
- Searching on the phone, e.g.
  `find /data/data/<package> -iname '*chip*' -o -iname '*matter*'` and
  `grep -rli -e fabric -e rcac -e noc /data/data/<package>/shared_prefs`.
- Copying a file off: `cp` it as root to `/data/local/tmp/`, `chmod 644` it,
  `adb pull` it into `evidence/`, then delete the copy on the phone. For
  many files, `tar czf /data/local/tmp/<name>.tgz <dirs>` as root, then pull
  that. Open
  SQLite databases on the Mac with `sqlite3`.
- Decode certificate and key values with `matter-cred`.

When you rely on something you read on the phone, save the command and its
output under `evidence/` so the claim can cite it.

## Snapshots

The storage changes as the apps do Matter work, so compare it before and
after an action instead of reading all of it each time. A snapshot is the
hash of every file (prefix the shell command with `su -c` on a physical
phone):

```console
adb -s <serial> shell "cd /data/data/<package> && find . -type f -not -path './cache/*' \
  -not -path './code_cache/*' -exec sha256sum {} +" | sort -k2 \
  > evidence/<session>-<phone>-storage-<label>.txt
```

Do the same for `/data/user_de/0/<package>` when it exists. Then
`diff` two snapshots.

Files hold the test accounts' tokens: keep copies in `evidence/` only.

## Native libraries

JADX does not decompile `.so` files, and the CHIP SDK usually ships as one
(e.g. `libCHIPController.so`). Unpack them from the APK under analysis (a
merged APK includes the native split):

```console
unzip -o -q <apk> 'lib/*' -d evidence/native
strings -a -n 6 evidence/native/lib/arm64-v8a/<lib>.so | grep -iE 'ipk|epoch|fabric|matter'
```

Hard-coded Matter values (such as an IPK epoch key) and function names worth
hooking with Frida show up this way.
