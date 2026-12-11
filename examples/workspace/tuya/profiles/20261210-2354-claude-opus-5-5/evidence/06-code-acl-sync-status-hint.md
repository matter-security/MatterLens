# Code: device-card hint "shared device cannot be connected over Matter" (session 06)

Source: decompiled/jadx/sources (Tuya Smart 7.13.3).

- `res/values/strings.xml:2114` `device_list_third_matter_control_alert` =
  "This shared device cannot be connected over Matter and can be used only after the sharer connect to it over the LAN."
  `device_list_third_matter_control_alert_limited` = the over-limit variant.
- `defpackage.g5q` (MatterDeviceRepository.kt) `#run`: for the current home's Matter devices,
  `getFabricManager().initFabric(...)` then (x4q) `getDevicesFabricNodes(devIds)` ->
  `zns#onSuccess`: map devId -> `DeviceNodeBean.control`; for third-party ("tripartite") Matter
  devices whose cached `AclSyncStatus` is missing / not complete / overLimit it calls
  `thing.m.matter.device.acl.sync.list` (post `deviceIds`) -> `AclSyncStatus{deviceId, syncStatus, overLimit}`.
- `g5q#D` / `#F0`: if `control == false` the card hint is
  `overLimit ? ..._limited : device_list_third_matter_control_alert`.
- `com.thingclips.smart.device.list.data.manager.a` (AclWriter.kt) `#onSuccess`: for each status with
  `syncStatus != 1 && !overLimit` and the device `_online_`, `IThingMatterFabricManager#writeAccessControlList(devId)`
  (`db70`), then `setSyncStatus(1)` locally (and optionally `readAccessControlSubjects`).
- Logging: `xc4.d` -> `L.i("new_device_list", ...)`, only through `L.sILogInterception` (not logcat;
  nothing in logcat on either phone).
