            if (numBdpdqbp2 != null) {
                return numBdpdqbp2.intValue();
            }
            return json.optInt(j + ":UINT");
        } catch (Throwable th) {
            L.e(bdpdqbp, "getAttributeInt failed, attributeId=" + j, th);
            return 0;
        }
    }

    public static void bdpdqbp(String str, long j, ChipClusters.DefaultClusterCallback defaultClusterCallback) {
        L.i(bdpdqbp, "writeActiveToken start");
        ThingMatterDeviceConnectManager.INSTANCE.getConnectedDevicePointer(com.thingclips.sdk.matterlib.bpbbqdb.qpppdqb().pppbppp().fabricId, j, new pppbppp(j, str, defaultClusterCallback));
    }

    public static void bdpdqbp(long j, ArrayList<Long> arrayList, ChipClusters.DefaultClusterCallback defaultClusterCallback) {
        com.thingclips.sdk.matterlib.bpbbqdb bpbbqdbVarQpppdqb = com.thingclips.sdk.matterlib.bpbbqdb.qpppdqb();
        if (bpbbqdbVarQpppdqb.getMainDeviceController() == null) {
            L.w(bdpdqbp, "mainDeviceController is null");
            defaultClusterCallback.onError(new RuntimeException("mainDeviceController is null"));
            return;
        }
        ChipClusters.AccessControlCluster accessControlCluster = new ChipClusters.AccessControlCluster(j, 0);
        ChipClusters.OperationalCredentialsCluster operationalCredentialsCluster = new ChipClusters.OperationalCredentialsCluster(j, 0);
        ArrayList arrayList2 = new ArrayList();
        arrayList.add(Long.valueOf(bpbbqdbVarQpppdqb.pbpdpdp()));
        long[] cats = MatterNocChainIssuer.INSTANCE.getCats();
        if (cats != null) {
            for (long j2 : cats) {
                arrayList.add(Long.valueOf(j2));
            }
        }
        L.i(bdpdqbp, "accessControlACL nodeIds = " + arrayList);
        operationalCredentialsCluster.readCurrentFabricIndexAttribute(new pbbppqb(arrayList, 4, 5, 2, arrayList2, accessControlCluster, defaultClusterCallback));
    }

    public static void bdpdqbp(long j, ArrayList<ChipAttributePath> arrayList, boolean z, IThingDataCallback<NodeState> iThingDataCallback) {
        ChipDeviceController mainDeviceController = com.thingclips.sdk.matterlib.bpbbqdb.qpppdqb().getMainDeviceController();
        if (mainDeviceController == null) {
            L.e(bdpdqbp, "Main DeviceController not initialized.");
            if (iThingDataCallback != null) {
            }
        }
    }

    public class pbbppqb implements ChipClusters.IntegerAttributeCallback {
        public final /* synthetic */ ArrayList bdpdqbp;
        public final /* synthetic */ int bppdpdq;
        public final /* synthetic */ ChipClusters.AccessControlCluster pbbppqb;
        public final /* synthetic */ int pdqppqb;
        public final /* synthetic */ ArrayList pppbppp;
        public final /* synthetic */ int qddqppb;
        public final /* synthetic */ ChipClusters.DefaultClusterCallback qpppdqb;

        public pbbppqb(ArrayList arrayList, int i, int i2, int i3, ArrayList arrayList2, ChipClusters.AccessControlCluster accessControlCluster, ChipClusters.DefaultClusterCallback defaultClusterCallback) {
            this.bdpdqbp = arrayList;
            this.pdqppqb = i;
            this.bppdpdq = i2;
            this.qddqppb = i3;
            this.pppbppp = arrayList2;
            this.pbbppqb = accessControlCluster;
            this.qpppdqb = defaultClusterCallback;
        }

        @Override // chip.devicecontroller.ChipClusters.BaseAttributeCallback
        public void onError(Exception exc) {
            this.qpppdqb.onError(exc);
        }

        @Override // chip.devicecontroller.ChipClusters.IntegerAttributeCallback
        public void onSuccess(int i) {
            b52.b(i, "accessControlACL fabricIndex = ", MatterClustersOperate.bdpdqbp);
            ArrayList arrayList = null;
            int i2 = 0;
            for (int i3 = 0; i3 < this.bdpdqbp.size(); i3++) {
                if (i3 % this.pdqppqb == 0) {
                    i2++;
                    if (i2 > 3) {
                        L.w(MatterClustersOperate.bdpdqbp, "ACL entry exhausted.");
                        break;
                    } else {
                        arrayList = new ArrayList();
                        this.pppbppp.add(new ChipStructs.AccessControlClusterAccessControlEntryStruct(Integer.valueOf(this.bppdpdq), Integer.valueOf(this.qddqppb), arrayList, null, Optional.empty(), Integer.valueOf(i)));
                    }
                }
                arrayList.add((Long) this.bdpdqbp.get(i3));
            }
            L.i(MatterClustersOperate.bdpdqbp, "accessControlACL: accessControlEntries: " + this.pppbppp);
            this.pbbppqb.writeAclAttribute(this.qpppdqb, this.pppbppp);
        }
    }

