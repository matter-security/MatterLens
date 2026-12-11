// /home/user/MatterLens/workspace/tuya/apks/7.13.3/decompiled/jadx/sources/com/thingclips/sdk/matter/presenter/ThingMatterDeviceConnectManager.java lines 438-474
    public void removeDeviceCacheAndConnection(String str) {
        try {
            bqpqpqb bqpqpqbVarBdpdqbp = bqpqpqb.bdpdqbp();
            ThingMatterDeviceBean matterDeviceBean = bqpqpqbVarBdpdqbp.getMatterDeviceBean(str);
            if (matterDeviceBean != null) {
                GatewayOnlineStatusMonitor.INSTANCE.removeGateway(str);
                bqpqpqbVarBdpdqbp.remove(str);
                dpdqppp.bdpdqbp().bdpdqbp(str);
                DatasetManagerInstance datasetManagerInstance = DatasetManagerInstance.INSTANCE;
                datasetManagerInstance.removeDatasetInfo(str);
                L.i(TAG, "matter device be removed, devId = " + str);
                long fabricId = matterDeviceBean.getFabricId();
                long nodeId = matterDeviceBean.getNodeId();
                long jBdpdqbp = bpbbqdb.qpppdqb().bdpdqbp(fabricId);
                if (jBdpdqbp != 0) {
                    String strBdpdqbp = qbbdpbq.bdpdqbp(jBdpdqbp, nodeId);
                    this.operationalDeviceMap.remove(strBdpdqbp);
                    ConnectedNode connectedNodeQddqppb = qqpddqd.qddqppb().qddqppb(strBdpdqbp);
                    if (connectedNodeQddqppb != null) {
                        if (matterDeviceBean.isThingMatter() || matterDeviceBean.isBelongGateway()) {
                            L.i(TAG, "matter device disconnect " + str);
                            disconnect(connectedNodeQddqppb);
                        } else {
                            L.i(TAG, "matter device removeMatterFabric " + str);
                            MatterClustersOperate.bdpdqbp(connectedNodeQddqppb.devicePointer);
                        }
                    }
                }
                if (matterDeviceBean.isThingMatter()) {
                    datasetManagerInstance.removeGatewayId(fabricId, str);
                }
            }
        } catch (Throwable th) {
            L.w(TAG, "matter device remove occur error, devId = " + str, th);
        }
    }


// /home/user/MatterLens/workspace/tuya/apks/7.13.3/decompiled/jadx/sources/com/thingclips/sdk/matterlib/qqpddqd.java lines 129-176 (qddqppb -> remove ConnectedNode, invalidatePointer)
    public ConnectedNode qddqppb(String str) {
        return bdpdqbp(str, true);
    }

    public Map<String, ConnectedNode> bppdpdq() {
        return this.bdpdqbp;
    }

    public ConnectedNode bdpdqbp(String str, boolean z) {
        return bdpdqbp(str, null, z);
    }

    public ConnectedNode bdpdqbp(ConnectedNode connectedNode) {
        return bdpdqbp(connectedNode.operationalDeviceName, connectedNode, true);
    }

    public final ConnectedNode bdpdqbp(String str, ConnectedNode connectedNode, boolean z) {
        if (TextUtils.isEmpty(str)) {
            L.w(pppbppp, "operationalName is null.");
            return null;
        }
        synchronized (this.bdpdqbp) {
            try {
                ConnectedNode connectedNode2 = this.bdpdqbp.get(str);
                if (connectedNode != null && connectedNode2 != connectedNode) {
                    return null;
                }
                if (connectedNode2 != null) {
                    connectedNode2.invalidatePointer();
                    this.bdpdqbp.remove(str);
                }
                Objects.toString(connectedNode2);
                if (connectedNode2 != null) {
                    qqpdpbp.bdpdqbp().pdqppqb(connectedNode2);
                }
                if (connectedNode2 != null && !TextUtils.isEmpty(connectedNode2.devId)) {
                    this.pdqppqb.remove(connectedNode2.devId);
                    ThingMatterDeviceConnectManager.INSTANCE.offline(connectedNode2);
                    if (z) {
                        bdqqbqd.pdqppqb().pdqppqb(str);
                    }
                }
                return connectedNode2;
            } catch (Throwable th) {
                throw th;
            }
        }
    }

// /home/user/MatterLens/workspace/tuya/apks/7.13.3/decompiled/jadx/sources/com/thingclips/sdk/device/qppddqq.java line 75 and 245-250 (cloud removal API)
    public static final String pbpdpdp = "thing.m.device.reset";
    public void bdpdqbp(String str, boolean z, Business.ResultListener<Boolean> resultListener) {
        ApiParams apiParamsB = qt4.b(pbpdpdp, GwBroadcastMonitorService.mVersion, "devId", str);
        apiParamsB.putPostData(com.thingclips.sdk.hardware.qbpppdb.pbpdbqp.pqdbppq, Boolean.valueOf(z));
        apiParamsB.setSessionRequire(true);
        asyncRequest(apiParamsB, Boolean.class, resultListener);
    }
