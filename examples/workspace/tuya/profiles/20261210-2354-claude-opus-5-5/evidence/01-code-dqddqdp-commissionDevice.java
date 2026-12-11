                if (matterActivatorCallback != null) {
                    MainThreadPoster.INSTANCE.post(new Runnable() { // from class: et70
                        @Override // java.lang.Runnable
                        public final void run() {
                            matterActivatorCallback.onError(MatterErrorCode.COMMON_ERROR, "NFC session expired; connect tag again");
                        }
                    });
                    return;
                }
                return;
            }
            pqdppqd = this;
        }
        L.i(ddbdqbd, "commissionDevice: gwId : " + connectResult.gwId + ", param.gwId ：" + this.pbbppqb.getGwId());
        SetupPayload setupPayload = this.pbbppqb.getSetupPayload();
        if (setupPayload == null) {
            L.w(ddbdqbd, "The SetupPayload is empty");
            pdqppqb(MatterErrorCode.ERROR_CODE_ILLEGAL_ARGUMENT, "SetupPayload is empty");
            return;
        }
        this.dpdbqdp = setupPayload;
        this.qqpddqd = null;
        String str = connectResult.uuid;
        long j = connectResult.nodeId;
        x79.a(j, "[commissionDevice] matter device node id is: ", ddqdbbd.pdqppqb);
        if (j == 0) {
            L.e(ddbdqbd, "invalid nodeId");
            pdqppqb(MatterErrorCode.ERROR_CODE_ILLEGAL_ARGUMENT, "invalid nodeId");
            return;
        }
        if (qqpddqd()) {
            qpppdqb();
        }
        ThingMatterDeviceBean thingMatterDeviceBean = new ThingMatterDeviceBean();
        this.pbddddb = thingMatterDeviceBean;
        thingMatterDeviceBean.setMatterDevUuid(str);
        this.pbddddb.setNodeId(j);
        this.pbddddb.setThingProductId(connectResult.thingProductId);
        this.pbddddb.setAccessType(!connectResult.isThingMatter ? 1 : 0);
        FabricInfo fabricInfoPppbppp = com.thingclips.sdk.matterlib.bpbbqdb.qpppdqb().pppbppp();
        if (fabricInfoPppbppp != null) {
            this.pbddddb.setFabricId(fabricInfoPppbppp.fabricId);
        }
        this.pbddddb.setDeviceTypeEnum(connectResult.typeEnum);
        com.thingclips.sdk.matterlib.bpbbqdb.qpppdqb().bppdpdq(j);
        RecordPairLog recordPairLog = RecordPairLog.INSTANCE;
        recordPairLog.token = this.pbbppqb.getToken();
        recordPairLog.updateStatType(connectResult.isThingMatter);
        recordPairLog.configStatStart();
        long timeOut = this.pbbppqb.getTimeOut();
        if (timeOut == 180) {
            timeOut = com.thingclips.sdk.mqtt.bqbdbqb.pbddddb;
        }
        if (timeOut <= 0) {
            timeOut = 10000;
        }
        long jElapsedRealtime = SystemClock.elapsedRealtime() + timeOut;
        this.pqdqqbd = jElapsedRealtime;
        this.qdpppbq = jElapsedRealtime;
        CountdownUtil countdownUtil = CountdownUtil.INSTANCE;
        countdownUtil.startCountdown(this.pbbppqb.getTimeOut());
        countdownUtil.setCountdownListener(new pqdbppq());
        String gwId = this.pbbppqb.getGwId();
        if (TextUtils.isEmpty(connectResult.gwId) && !TextUtils.isEmpty(gwId)) {
            connectResult.gwId = this.pbbppqb.getGwId();
        }
        pppbppp();
        MatterNocChainIssuer.INSTANCE.setCommissioner(this);
        qpqbbpp.bdpdqbp().bdpdqbp(this);
    }

    public final void qpbpqpq() {
        if (this.pqdbppq.typeEnum == MatterDeviceTypeEnum.THREAD) {
            dpdqppp();
        } else {
            qddqppb((String) null);
            qbdqpqq.pdqppqb().bdpdqbp(j2, iBdpdqbp, bpqqdpqVar, i, str2, str, i2, this.pbddddb, j, str3, "");
        }
    }

    public final void bdpdqbp(DeviceBean deviceBean, ThingMatterDeviceBean thingMatterDeviceBean) {
        long nodeId = thingMatterDeviceBean.getNodeId();
        String productId = deviceBean.getProductId();
        String devId = deviceBean.getDevId();
        ModuleBusiness moduleBusiness = ModuleBusiness.INSTANCE;
        boolean zIsThreadUnderAvailableGw = moduleBusiness.isThreadUnderAvailableGw(deviceBean);
        boolean zIsLowPower = moduleBusiness.isLowPower(productId);
        if (!zIsThreadUnderAvailableGw && !zIsLowPower) {
            L.i(ddqdbbd.pdqppqb, "save active device info, and write fabric name and acl");
            com.thingclips.sdk.matter.presenter.pdqppqb.pdqppqb().bdpdqbp(deviceBean, thingMatterDeviceBean);
            bdpdqbp(deviceBean, nodeId);
        } else {
            L.i(ddqdbbd.pdqppqb, "low power device or thread under gw, do not save active device info isThreadUnderGw： " + zIsThreadUnderAvailableGw + " isLowPower: " + zIsLowPower);
            com.thingclips.sdk.matter.presenter.pdqppqb.pdqppqb().pdqppqb(devId);
        }
        if (moduleBusiness.isThingGateway(deviceBean)) {
            DatasetManagerInstance.INSTANCE.saveDataset(devId);
        }
    }

    public static void bdpdqbp(DeviceBean deviceBean, long j) {
        L.i(ddbdqbd, "writeFabricNameAndACL");
        ThingMatterDeviceConnectManager thingMatterDeviceConnectManager = ThingMatterDeviceConnectManager.INSTANCE;
        if (thingMatterDeviceConnectManager.isOnline(deviceBean.devId)) {
            com.thingclips.sdk.matterlib.pbpqqdp.pdqppqb().bdpdqbp(j);
            if (deviceBean.isTripartiteMatter()) {
                com.thingclips.sdk.matter.presenter.pdqppqb.pdqppqb().writeAccessControlList(deviceBean.devId, null);
                return;
            }
            return;
        }
        thingMatterDeviceConnectManager.registerMatterOnlineListener(new bpbbqdb(deviceBean, j));
    }

    public final void bdpdqbp(final int i) {
        MatterActivatorCallback matterActivatorCallback = this.qpppdqb;
        if (matterActivatorCallback instanceof MatterActivatorExtCallback) {
