# Reading the app's code

The APK under analysis is available in three forms. Search the files on disk;
use the JADX MCP server for navigation only.

| Form | Where | Use it for |
| --- | --- | --- |
| Decompiled Java | `<APK directory>/decompiled/jadx/sources/`; resources and `AndroidManifest.xml` in `.../decompiled/jadx/resources/` | finding things (`rg`), reading code |
| smali | `<APK directory>/decompiled/smali/smali/`, one folder per dex (`classes`, `classes2`, ...), then the package path | methods jadx failed on; exact constants, string literals, call order |
| JADX MCP server | JADX-GUI with the APK loaded | cross-references (`get_xrefs_to_class` / `_method` / `_field`), a class's methods and fields, renaming obfuscated names as you understand them |

## Use

```console
rg -l 'getMatterCert|NOCChainIssuer' <dir>/decompiled/jadx/sources
rg -n --type java -C3 '"/api/v1/' <dir>/decompiled/jadx/sources/<package path>
find <dir>/decompiled/smali/smali -path '*/a/b/C.smali'
jadx --single-class <class> --single-class-output work/<file> <apk>   # one class into a file
jadx -d work/<name> --show-bad-code <apk or dex>                    # another APK or dex
```

Names are often obfuscated (`_m_j.ikh`, `OooO0o`). Search for what survives
obfuscation and follow it: URL paths, JSON keys, log tags, exception
messages, class names of the CHIP SDK (`chip.devicecontroller.*`), Android
API calls (`KeyPairGenerator`, `KeyStore`).

## Evidence

Cite code as `class#method` plus the file path under `decompiled/`; save an
excerpt into `evidence/` when the claim depends on its exact text.
