# Code: what makes the app connect (CASE) to a home's Matter device (session 05)

Read by a sub-agent from apks/7.13.3/decompiled/jadx/sources (paths relative), not seen running.

1. defpackage/g5q#run (MatterDeviceRepository): home's isMatter() devices -> initFabric(ctx, homeId, cb) (:279).
2. com/thingclips/sdk/matter/presenter/pdqppqb#initFabric (:672): skip if already initialised (:682);
   FabricInfo from storage key pbpdbqp+gid (:701/:1078) if RCAC valid, else cloud; bppdpdq.run (:108) creates the controller
   ("Joined the fabric at index N").
3. callback x4q -> getDevicesFabricNodes(devIds) (:662): clears operationalDeviceMap, calls smartlife.m.matter.device.node.batch.get;
   on error falls back to MMKV cache DEVICE_NODE_<devId> (pdqppqb:240-246); on success caches it (:229).
4. pdqppqb#bdpdqbp(ArrayList<DeviceNodeBean>) (:898) -> per device:
5. pdqppqb#bdpdqbp(DeviceNodeBean, ThingMatterDeviceBean) (:1017):
     if (node.fabricId == mainFabricId) {
         if (node.control) -> "start matter device connect" -> addOperationalDevice
         else if cloudOnline -> "Device does not have access." ; notifyAccessControlList (MQTT matterACLSync, :722)
         else -> log only
     } else if (node.control) -> "start matter share device connect" (per-device NOC)
6. ThingMatterDeviceConnectManager#resolveAllDevice (:475) iterates operationalDeviceMap only -> mDNS resolve -> connect (:311)
   -> getConnectedDevicePointer (Sigma1).
7. ACL rewrite: pdqppqb#writeAccessControlList (:790) needs a phone with a live session (isOnline, :801);
   owner-side AclWriter device/list/data/manager/a.java:97. MQTT protocol 23 report (:589-608) triggers a new node fetch.

No check on role / isShare / isAdmin on this path; only the cloud's `control` flag and fabricId.
Release build: none of these log strings appear in logcat (grep count 0 on both phones, session 05).
