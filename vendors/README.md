# Vendors

One folder per vendor ecosystem under test, holding what MatterLens needs to
know about it. Large or machine-specific artifacts (APKs, screenshots, run
output) go to `workspace/<vendor>/` instead, which is ignored by git.

```
vendors/
  <vendor>/
    app.toml                the vendor app under test: version, source, checksums,
                            which files to install and which APK to analyse
    <vendor>-notes.md       what a person knows about the ecosystem (below)
  testbed-state.example.md  template for workspace/<vendor>/testbed-state.md
```

Apps installed from Google Play are often split (`base.apk` plus
`split_config.*.apk`). Pull every file (`adb shell pm path <package>`), install
them together with `adb install-multiple`, and merge them into one APK for
JADX with [`apkeditor`](../toolbox/apkeditor/README.md).

Record in `app.toml` `[sha256]` every file the agents analyse, the merged APK
too. When Matter code lives in another package that updates on its own (Google
Play services for Google Home), pull the analysed parts next to the APK,
record them as well, and name the package and version under `[[components]]`
so that preflight compares it with the phones.

## Vendor notes

`<vendor>-notes.md` (e.g. `xiaomi/xiaomi-notes.md`) describes the ecosystem
as a user sees it; no technical background is needed. Agents read it instead
of exploring every app screen, since each vendor's UI is different and
exploring it is slow.

- **First line**: the app and version the notes were written from, e.g.
  `Observed in the Tuya Smart app 7.13.3.`
- **Participants**: whether a hub is needed, and whether the phone or the hub
  commissions and controls Matter devices.
- **Home sharing**: where it lives in the app, the roles a member can have and
  what each may do. Say which mechanism each kind of sharing uses: the
  vendor's cloud delegation (a home or a single device shared with another
  account), or Matter multi-admin (a device shared with another ecosystem
  through a commissioning window). Steps an agent can work out once it is on
  the screen (accepting an invitation, changing a role) can be left out.
- **Anything else worth knowing**: network requirements (e.g. the phone must
  be on the hub's Wi-Fi name), app or device problems that are not the
  testbed's fault, how the testbed accommodates them.

Write only what was observed in the apps, without links to vendor help pages.
Leave out what profiling is meant to find (which credentials the cloud hands
out, how its APIs behave, what ends up in a device's ACL): notes that already
contain it would give the agent the answers.

## Testbed

How a person prepares the testbed before profiling is in the main
[README](../README.md#how-to-run); `matterlens preflight` is described in
[`docs/profiling.md`](../docs/profiling.md#preflight).
