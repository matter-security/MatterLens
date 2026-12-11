# hermes-dec

[hermes-dec](https://github.com/P1sec/hermes-dec) reads the Hermes bytecode
that React Native apps ship instead of JavaScript
(`assets/index.android.bundle`, starting with the bytes `c6 1f bc 03`). JADX
shows only such an app's Java and native shell; its logic, API calls and
strings are in the bundle. Version 0.1.8 handles bytecode versions up to 99.

```console
hbc-file-parser    index.android.bundle               # header: bytecode version, counts
hbc-disassembler   index.android.bundle bundle.hasm   # bytecode listing
hbc-decompiler     index.android.bundle bundle.js     # pseudo-JavaScript
```

Extract the bundle from the APK first (`unzip -p <apk> assets/index.android.bundle > …`).
The decompiled output is large and approximate; search it with `rg`.
