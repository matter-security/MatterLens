# apkeditor

[APKEditor](https://github.com/REAndroid/APKEditor) merges a split app
(`base.apk` plus `split_config.*.apk`, as installed from Google Play) into a
single standard APK.

For an agent or analyst it turns what was pulled from a phone into one file
that JADX and other tools open as a whole, with the native libraries and
resources of the splits included:

```console
apkeditor m -i <directory with base.apk and splits> -o merged.apk
```

The merged APK is unsigned and meant for analysis. To install the app on a
phone, install the original files instead, which keeps the vendor's signature:
`adb install-multiple base.apk split_config.*.apk`.
