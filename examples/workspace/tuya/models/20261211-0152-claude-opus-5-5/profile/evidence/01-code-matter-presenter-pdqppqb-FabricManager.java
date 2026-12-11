package com.thingclips.sdk.matter.presenter;

import android.content.Context;
import android.text.TextUtils;
import android.util.Base64;
import androidx.annotation.Nullable;
import androidx.annotation.RequiresApi;
import chip.devicecontroller.ChipClusters;
import chip.devicecontroller.ChipDeviceController;
import chip.devicecontroller.ChipStructs;
import chip.devicecontroller.KeypairDelegate;
import com.alibaba.fastjson.JSON;
import com.alibaba.fastjson.JSONArray;
import com.alibaba.fastjson.JSONObject;
import com.thingclips.sdk.core.PluginManager;
import com.thingclips.sdk.matter.bean.FabricInfo;
import com.thingclips.sdk.matter.business.DatasetManagerInstance;
import com.thingclips.sdk.matter.business.ModuleBusiness;
import com.thingclips.sdk.matter.config.MatterErrorCode;
import com.thingclips.sdk.matter.control.ThingGatewayProxyController;
import com.thingclips.sdk.matter.control.ThingMatterController;
import com.thingclips.sdk.matter.control.cache.EngineFileCacheManager;
import com.thingclips.sdk.matter.discover.nsd.NsdResolver;
import com.thingclips.sdk.matter.model.bean.DeviceACLInfo;
import com.thingclips.sdk.matter.presenter.connect.GatewayOnlineStatusMonitor;
import com.thingclips.sdk.matter.util.OperationalKeypairDelegate;
import com.thingclips.sdk.matterlib.bpbbqdb;
import com.thingclips.sdk.matterlib.bqbppdq;
import com.thingclips.sdk.matterlib.bqpqpqb;
import com.thingclips.sdk.matterlib.ddbdqbd;
import com.thingclips.sdk.matterlib.dpdqppp;
import com.thingclips.sdk.matterlib.qbbdpbq;
import com.thingclips.sdk.matterlib.qbpppdb;
import com.thingclips.sdk.matterlib.qqdqqpd;
import com.thingclips.sdk.matterlib.qqqpdpb;
import com.thingclips.smart.android.common.task.ThingExecutor;
import com.thingclips.smart.android.common.utils.L;
import com.thingclips.smart.android.hardware.bean.HgwBean;
import com.thingclips.smart.android.mqtt.IThingMqttInterceptListener;
import com.thingclips.smart.android.mqtt.MqttMessageBean;
import com.thingclips.smart.home.sdk.callback.IThingResultCallback;
import com.thingclips.smart.interior.api.IThingDevicePlugin;
import com.thingclips.smart.interior.api.IThingHardwarePlugin;
import com.thingclips.smart.interior.device.IThingHardwareOnlineStatusListener;
import com.thingclips.smart.interior.device.bean.DeviceRespBean;
import com.thingclips.smart.sdk.ThingBaseSdk;
import com.thingclips.smart.sdk.api.IResultCallback;
import com.thingclips.smart.sdk.api.IThingDataCallback;
import com.thingclips.smart.sdk.api.IThingDeviceListManager;
import com.thingclips.smart.sdk.api.IThingMatterDevicePlugin;
import com.thingclips.smart.sdk.api.IThingMatterFabricManager;
import com.thingclips.smart.sdk.bean.DeviceBean;
import com.thingclips.smart.sdk.bean.DeviceNodeBean;
import com.thingclips.smart.sdk.bean.OpenFabricInfo;
import com.thingclips.smart.sdk.bean.ThingMatterDeviceBean;
import defpackage.ec5;
import defpackage.i58;
import defpackage.ida;
import defpackage.lh7;
import defpackage.lka;
import defpackage.lwa;
import defpackage.oy8;
import defpackage.rm5;
import defpackage.ta3;
import defpackage.vx8;
import defpackage.x79;
import defpackage.zna;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Iterator;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.concurrent.CopyOnWriteArraySet;

/* JADX INFO: loaded from: classes10.dex */
@RequiresApi
public class pdqppqb implements IThingMatterFabricManager, IThingHardwareOnlineStatusListener {
    public static final String dpdbqdp = "matterACLSync";
    public static final String pbpdbqp = "FABRIC_v2_";
    public static final String pbpdpdp = "thing_matter  FabricInfoManager";
    public static final int pqdbppq = 3;
    public IThingMatterDevicePlugin.DeviceControllerInitCallback bppdpdq;
    public volatile OpenFabricInfo pbddddb;
    public volatile long pdqppqb;
    public final ConcurrentHashMap<String, DeviceNodeBean> qddqppb = new ConcurrentHashMap<>();
    public volatile boolean pppbppp = false;
    public final List<IThingDataCallback<OpenFabricInfo>> pbbppqb = new CopyOnWriteArrayList();
    public volatile long qpppdqb = 0;
    public final qqqpdpb bdpdqbp = new qqqpdpb();

    public class bppdpdq implements Runnable {
        public final /* synthetic */ FabricInfo bdpdqbp;
        public final /* synthetic */ OpenFabricInfo bppdpdq;
        public final /* synthetic */ IThingDataCallback pdqppqb;

        public bppdpdq(FabricInfo fabricInfo, IThingDataCallback iThingDataCallback, OpenFabricInfo openFabricInfo) {
            this.bdpdqbp = fabricInfo;
            this.pdqppqb = iThingDataCallback;
            this.bppdpdq = openFabricInfo;
        }

        @Override // java.lang.Runnable
        public void run() {
            bpbbqdb bpbbqdbVarQpppdqb = bpbbqdb.qpppdqb();
            bpbbqdbVarQpppdqb.pbbppqb(this.bdpdqbp);
            ChipDeviceController mainDeviceController = bpbbqdbVarQpppdqb.getMainDeviceController();
            if (mainDeviceController == null) {
                L.e(pdqppqb.pbpdpdp, "createMainController failed, mainDeviceController is null.");
                IThingDataCallback iThingDataCallback = this.pdqppqb;
                if (iThingDataCallback != null) {
                    iThingDataCallback.bdpdqbp(MatterErrorCode.ERROR_CODE_DEVICE_CONTROLLER_UNINITIALIZED, "Device controller init failed.");
                    return;
                }
                return;
            }
            qbpppdb.bdpdqbp().bdpdqbp(mainDeviceController);
            ThingMatterController.INSTANCE.init();
            bqbppdq.pdqppqb().bppdpdq();
            IThingDataCallback iThingDataCallback2 = this.pdqppqb;
            if (iThingDataCallback2 != null) {
                iThingDataCallback2.pdqppqb(this.bppdpdq);
            }
            if (pdqppqb.this.qddqppb.isEmpty()) {
                return;
            }
            L.i(pdqppqb.pbpdpdp, "pendingDeviceNodesMap not empty, start connect");
            Iterator<DeviceNodeBean> it = pdqppqb.this.qddqppb.values().iterator();
            while (it.hasNext()) {
                pdqppqb.this.bdpdqbp(it.next());
            }
            pdqppqb.this.qddqppb.clear();
            ThingMatterDeviceConnectManager.INSTANCE.resolveAllDevice();
        }
    }

    public class dpdbqdp implements IResultCallback {
        public final /* synthetic */ IThingResultCallback bdpdqbp;

        public dpdbqdp(IThingResultCallback iThingResultCallback) {
            this.bdpdqbp = iThingResultCallback;
        }

        @Override // com.thingclips.smart.sdk.api.IResultCallback
        public void onError(String str, String str2) {
            ida.a("notifyAccessControlList code", str, " message:", str2, pdqppqb.pbpdpdp);
            IThingResultCallback iThingResultCallback = this.bdpdqbp;
            if (iThingResultCallback != null) {
                iThingResultCallback.onError(MatterErrorCode.ERROR_CODE_NOTIFY_ACL_FAILED, str2);
            }
        }

        @Override // com.thingclips.smart.sdk.api.IResultCallback
        public void onSuccess() {
            L.i(pdqppqb.pbpdpdp, "notifyAccessControlList send success.");
            IThingResultCallback iThingResultCallback = this.bdpdqbp;
            if (iThingResultCallback != null) {
                iThingResultCallback.onSuccess(Boolean.TRUE);
            }
        }
    }

    public class pbbppqb implements IThingDataCallback<OpenFabricInfo> {
        public final /* synthetic */ long bdpdqbp;
        public final /* synthetic */ IThingDataCallback pdqppqb;

        public pbbppqb(long j, IThingDataCallback iThingDataCallback) {
            this.bdpdqbp = j;
            this.pdqppqb = iThingDataCallback;
        }

        @Override // com.thingclips.smart.sdk.api.IThingDataCallback
        /* JADX INFO: renamed from: bdpdqbp, reason: merged with bridge method [inline-methods] */
        public void pdqppqb(OpenFabricInfo openFabricInfo) {
            pdqppqb.this.pbddddb = openFabricInfo;
            pdqppqb.this.qpppdqb = this.bdpdqbp;
            IThingDataCallback iThingDataCallback = this.pdqppqb;
            if (iThingDataCallback != null) {
                iThingDataCallback.pdqppqb(openFabricInfo);
            }
            Iterator<IThingDataCallback<OpenFabricInfo>> it = pdqppqb.this.pbbppqb.iterator();
            while (it.hasNext()) {
                it.next().pdqppqb(openFabricInfo);
            }
            pdqppqb.this.pbbppqb.clear();
            pdqppqb.this.pppbppp = false;
            IThingMatterDevicePlugin.DeviceControllerInitCallback deviceControllerInitCallback = pdqppqb.this.bppdpdq;
            if (deviceControllerInitCallback != null) {
                deviceControllerInitCallback.onInitialized();
            }
        }

        @Override // com.thingclips.smart.sdk.api.IThingDataCallback
        /* JADX INFO: renamed from: onError */
        public void bdpdqbp(String str, String str2) {
            pdqppqb.this.qpppdqb = 0L;
            pdqppqb.this.pbddddb = null;
            IThingDataCallback iThingDataCallback = this.pdqppqb;
            if (iThingDataCallback != null) {
                iThingDataCallback.bdpdqbp(str, str2);
            }
            Iterator<IThingDataCallback<OpenFabricInfo>> it = pdqppqb.this.pbbppqb.iterator();
            while (it.hasNext()) {
                it.next().bdpdqbp(str, str2);
            }
            pdqppqb.this.pbbppqb.clear();
            pdqppqb.this.pppbppp = false;
        }
    }

    public class pbddddb implements IThingDataCallback<ArrayList<DeviceNodeBean>> {
        public final /* synthetic */ IThingDataCallback bdpdqbp;
        public final /* synthetic */ Set pdqppqb;

        public class bdpdqbp implements Runnable {
            public final /* synthetic */ ArrayList bdpdqbp;

            public bdpdqbp(ArrayList arrayList) {
                this.bdpdqbp = arrayList;
            }

            @Override // java.lang.Runnable
            public void run() {
                pdqppqb.this.bdpdqbp(this.bdpdqbp);
                dpdqppp.bdpdqbp().bdpdqbp(this.bdpdqbp);
            }
        }

        /* JADX INFO: renamed from: com.thingclips.sdk.matter.presenter.pdqppqb$pbddddb$pdqppqb, reason: collision with other inner class name */
        public class RunnableC0674pdqppqb implements Runnable {
            public RunnableC0674pdqppqb() {
            }

            @Override // java.lang.Runnable
            public void run() {
                L.i(pdqppqb.pbpdpdp, "getDevicesFabricNodes load cache from storage.");
                ArrayList<DeviceNodeBean> arrayListBdpdqbp = dpdqppp.bdpdqbp().bdpdqbp(pbddddb.this.pdqppqb);
                L.i(pdqppqb.pbpdpdp, "getDevicesFabricNodes load cache from storage: " + arrayListBdpdqbp);
                if (arrayListBdpdqbp.isEmpty()) {
                    L.i(pdqppqb.pbpdpdp, "getDevicesFabricNodes onError: not match exist cache.");
                } else {
                    pdqppqb.this.bdpdqbp(arrayListBdpdqbp);
                }
            }
        }

        public pbddddb(IThingDataCallback iThingDataCallback, Set set) {
            this.bdpdqbp = iThingDataCallback;
            this.pdqppqb = set;
        }

        @Override // com.thingclips.smart.sdk.api.IThingDataCallback
        /* JADX INFO: renamed from: bdpdqbp, reason: merged with bridge method [inline-methods] */
        public void pdqppqb(ArrayList<DeviceNodeBean> arrayList) {
            L.i(pdqppqb.pbpdpdp, "getDevicesFabricNodes onSuccess: " + arrayList);
            ThingExecutor.getInstance().excutorCallerRunsPolicy(new bdpdqbp(arrayList));
            IThingDataCallback iThingDataCallback = this.bdpdqbp;
            if (iThingDataCallback != null) {
                iThingDataCallback.pdqppqb(arrayList);
            }
        }

        @Override // com.thingclips.smart.sdk.api.IThingDataCallback
        /* JADX INFO: renamed from: onError */
        public void bdpdqbp(String str, String str2) {
            ida.a("getDevicesFabricNodes errorCode: ", str, " errorMessage:", str2, pdqppqb.pbpdpdp);
            IThingDataCallback iThingDataCallback = this.bdpdqbp;
            if (iThingDataCallback != null) {
                iThingDataCallback.bdpdqbp(str, str2);
            }
            ThingExecutor.getInstance().excutorCallerRunsPolicy(new RunnableC0674pdqppqb());
        }
    }

    public class pbpdbqp implements IThingDataCallback<ArrayList<DeviceACLInfo>> {
        public final /* synthetic */ ThingMatterDeviceBean bdpdqbp;
        public final /* synthetic */ IThingResultCallback pdqppqb;

        public pbpdbqp(ThingMatterDeviceBean thingMatterDeviceBean, IThingResultCallback iThingResultCallback) {
            this.bdpdqbp = thingMatterDeviceBean;
            this.pdqppqb = iThingResultCallback;
        }

        @Override // com.thingclips.smart.sdk.api.IThingDataCallback
        /* JADX INFO: renamed from: bdpdqbp, reason: merged with bridge method [inline-methods] */
        public void pdqppqb(ArrayList<DeviceACLInfo> arrayList) {
            if (arrayList == null || arrayList.size() <= 0) {
                L.e(pdqppqb.pbpdpdp, "writeAccessControlList cloud node list is empty.");
                IThingResultCallback iThingResultCallback = this.pdqppqb;
                if (iThingResultCallback != null) {
                    iThingResultCallback.onError(MatterErrorCode.ERROR_CODE_CLOUD_ACL_EMPTY, "cloud access control list is empty.");
                    return;
                }
                return;
            }
            L.i(pdqppqb.pbpdpdp, "acl data request success, start write: " + arrayList);
            FabricInfo fabricInfoPppbppp = bpbbqdb.qpppdqb().pppbppp();
            if (fabricInfoPppbppp != null) {
                zna.b(fabricInfoPppbppp.nodeId, pdqppqb.pbpdpdp, new StringBuilder("current node id is "));
            }
            pdqppqb.this.bdpdqbp(arrayList, this.bdpdqbp, this.pdqppqb);
        }

        @Override // com.thingclips.smart.sdk.api.IThingDataCallback
        /* JADX INFO: renamed from: onError */
        public void bdpdqbp(String str, String str2) {
            IThingResultCallback iThingResultCallback = this.pdqppqb;
            if (iThingResultCallback != null) {
                iThingResultCallback.onError(str, str2);
            }
        }
    }

    public class pbpdpdp implements Runnable {
        public final /* synthetic */ Set bdpdqbp;
        public final /* synthetic */ IThingDataCallback pdqppqb;

        public pbpdpdp(Set set, IThingDataCallback iThingDataCallback) {
            this.bdpdqbp = set;
            this.pdqppqb = iThingDataCallback;
        }

        @Override // java.lang.Runnable
        public void run() {
            ArrayList<DeviceNodeBean> arrayListBdpdqbp = dpdqppp.bdpdqbp().bdpdqbp(this.bdpdqbp);
            if (arrayListBdpdqbp.isEmpty()) {
                L.i(pdqppqb.pbpdpdp, "getDevicesFabricNodes onError: not match exist cache.");
            } else {
                pdqppqb.this.bdpdqbp(arrayListBdpdqbp);
            }
            this.pdqppqb.pdqppqb(arrayListBdpdqbp);
        }
    }

    /* JADX INFO: renamed from: com.thingclips.sdk.matter.presenter.pdqppqb$pdqppqb, reason: collision with other inner class name */
    public class RunnableC0675pdqppqb implements Runnable {
        public final /* synthetic */ FabricInfo bdpdqbp;
        public final /* synthetic */ DeviceNodeBean pdqppqb;

        public RunnableC0675pdqppqb(FabricInfo fabricInfo, DeviceNodeBean deviceNodeBean) {
            this.bdpdqbp = fabricInfo;
            this.pdqppqb = deviceNodeBean;
        }

        @Override // java.lang.Runnable
        public void run() {
            bpbbqdb bpbbqdbVarQpppdqb = bpbbqdb.qpppdqb();
            if (bpbbqdbVarQpppdqb.pppbppp(this.bdpdqbp) != null) {
                pdqppqb.this.bdpdqbp(this.pdqppqb, bpbbqdbVarQpppdqb.bdpdqbp(this.bdpdqbp.fabricId));
            }
        }
    }

    public class pppbppp implements IThingDataCallback<FabricInfo> {
        public final /* synthetic */ IThingDataCallback bdpdqbp;
        public final /* synthetic */ long pdqppqb;

        public pppbppp(IThingDataCallback iThingDataCallback, long j) {
            this.bdpdqbp = iThingDataCallback;
            this.pdqppqb = j;
        }

        @Override // com.thingclips.smart.sdk.api.IThingDataCallback
        /* JADX INFO: renamed from: bdpdqbp, reason: merged with bridge method [inline-methods] */
        public void pdqppqb(FabricInfo fabricInfo) {
            if (fabricInfo == null || TextUtils.isEmpty(fabricInfo.rcac)) {
                L.e(pdqppqb.pbpdpdp, "Fabric json is illegal.");
                IThingDataCallback iThingDataCallback = this.bdpdqbp;
                if (iThingDataCallback != null) {
                    iThingDataCallback.bdpdqbp(MatterErrorCode.ERROR_CODE_ILLEGAL_FABRIC_INFO, "fabric cert is empty.");
                    return;
                }
                return;
            }
            fabricInfo.ownerId = this.pdqppqb;
            L.e(pdqppqb.pbpdpdp, "Fabric init success.");
            pdqppqb.this.bdpdqbp(this.pdqppqb, fabricInfo);
            OpenFabricInfo openFabricInfo = new OpenFabricInfo();
            openFabricInfo.fabricId = fabricInfo.fabricId;
            openFabricInfo.nodeId = fabricInfo.nodeId;
            openFabricInfo.gid = this.pdqppqb;
            pdqppqb.this.bdpdqbp(fabricInfo, this.bdpdqbp, openFabricInfo);
        }

        @Override // com.thingclips.smart.sdk.api.IThingDataCallback
        /* JADX INFO: renamed from: onError */
        public void bdpdqbp(String str, String str2) {
            IThingDataCallback iThingDataCallback = this.bdpdqbp;
            if (iThingDataCallback != null) {
                iThingDataCallback.bdpdqbp(str, str2);
            }
        }
    }

    public class pqdbppq implements com.thingclips.sdk.matter.presenter.bdpdqbp.pbbppqb<ChipClusters.OperationalCredentialsCluster> {
        public final /* synthetic */ ThingMatterDeviceBean bdpdqbp;
        public final /* synthetic */ ArrayList bppdpdq;
        public final /* synthetic */ IThingResultCallback pdqppqb;

        public class bdpdqbp implements ChipClusters.IntegerAttributeCallback {

            /* JADX INFO: renamed from: com.thingclips.sdk.matter.presenter.pdqppqb$pqdbppq$bdpdqbp$bdpdqbp, reason: collision with other inner class name */
            public class C0676bdpdqbp implements com.thingclips.sdk.matter.presenter.bdpdqbp.pbbppqb<ChipClusters.AccessControlCluster> {
                public final /* synthetic */ int bdpdqbp;

                /* JADX INFO: renamed from: com.thingclips.sdk.matter.presenter.pdqppqb$pqdbppq$bdpdqbp$bdpdqbp$bdpdqbp, reason: collision with other inner class name */
                public class C0677bdpdqbp implements ChipClusters.DefaultClusterCallback {
                    public final /* synthetic */ ArrayList bdpdqbp;
                    public final /* synthetic */ ChipClusters.AccessControlCluster pdqppqb;

                    /* JADX INFO: renamed from: com.thingclips.sdk.matter.presenter.pdqppqb$pqdbppq$bdpdqbp$bdpdqbp$bdpdqbp$bdpdqbp, reason: collision with other inner class name */
                    public class C0678bdpdqbp implements IThingDataCallback<Boolean> {
                        public C0678bdpdqbp() {
                        }

                        @Override // com.thingclips.smart.sdk.api.IThingDataCallback
                        /* JADX INFO: renamed from: bdpdqbp, reason: merged with bridge method [inline-methods] */
                        public void pdqppqb(Boolean bool) {
                            L.i(pdqppqb.pbpdpdp, "report success " + pqdbppq.this.bdpdqbp.getDevId());
                            IThingResultCallback iThingResultCallback = pqdbppq.this.pdqppqb;
                            if (iThingResultCallback != null) {
                                iThingResultCallback.onSuccess(bool);
                            }
                        }

                        @Override // com.thingclips.smart.sdk.api.IThingDataCallback
                        /* JADX INFO: renamed from: onError */
                        public void bdpdqbp(String str, String str2) {
                            IThingResultCallback iThingResultCallback = pqdbppq.this.pdqppqb;
                            if (iThingResultCallback != null) {
                                iThingResultCallback.onError(str, str2);
                            }
                        }
                    }

                    /* JADX INFO: renamed from: com.thingclips.sdk.matter.presenter.pdqppqb$pqdbppq$bdpdqbp$bdpdqbp$bdpdqbp$pdqppqb, reason: collision with other inner class name */
                    public class C0679pdqppqb implements ChipClusters.AccessControlCluster.AclAttributeCallback {
                        public C0679pdqppqb() {
                        }

                        @Override // chip.devicecontroller.ChipClusters.BaseAttributeCallback
                        public void onError(Exception exc) {
                            L.w(pdqppqb.pbpdpdp, "read device acl onError: ", exc);
                        }

                        @Override // chip.devicecontroller.ChipClusters.AccessControlCluster.AclAttributeCallback
                        public void onSuccess(List<ChipStructs.AccessControlClusterAccessControlEntryStruct> list) {
                            i58.b("read device acl: ", pdqppqb.pbpdpdp, list);
                        }
                    }

                    public C0677bdpdqbp(ArrayList arrayList, ChipClusters.AccessControlCluster accessControlCluster) {
                        this.bdpdqbp = arrayList;
                        this.pdqppqb = accessControlCluster;
                    }

                    @Override // chip.devicecontroller.ChipClusters.BaseClusterCallback
                    public void onError(Exception exc) {
                        L.w(pdqppqb.pbpdpdp, "writeAclAttribute failed", exc);
                        IThingResultCallback iThingResultCallback = pqdbppq.this.pdqppqb;
                        if (iThingResultCallback != null) {
                            iThingResultCallback.onError(MatterErrorCode.ERROR_CODE_WRITE_ACL_FAILED, exc != null ? exc.toString() : "writeAclAttribute failed");
                        }
                    }

                    @Override // chip.devicecontroller.ChipClusters.DefaultClusterCallback
                    public void onSuccess() {
                        L.i(pdqppqb.pbpdpdp, "write acl success, start report: " + this.bdpdqbp);
                        pqdbppq pqdbppqVar = pqdbppq.this;
                        pdqppqb.this.bdpdqbp.bdpdqbp(pqdbppqVar.bdpdqbp.getDevId(), this.bdpdqbp, true, new C0678bdpdqbp());
                        this.pdqppqb.readAclAttribute(new C0679pdqppqb());
                    }
                }

                public C0676bdpdqbp(int i) {
                    this.bdpdqbp = i;
                }

                @Override // com.thingclips.sdk.matter.presenter.bdpdqbp.pbbppqb
                public void bdpdqbp(long j, @Nullable ChipClusters.AccessControlCluster accessControlCluster) {
                    if (accessControlCluster == null) {
                        L.e(pdqppqb.pbpdpdp, "connect device failed.");
                        IThingResultCallback iThingResultCallback = pqdbppq.this.pdqppqb;
                        if (iThingResultCallback != null) {
                            iThingResultCallback.onError(MatterErrorCode.CONNECT_DEVICE_FAILED, "connect device failed.");
                            return;
                        }
                        return;
                    }
                    L.i(pdqppqb.pbpdpdp, "getConnectedDevicePointer success " + pqdbppq.this.bdpdqbp.getDevId());
                    if (bpbbqdb.qpppdqb().getDeviceController(pqdbppq.this.bdpdqbp.getFabricId()) == null) {
                        L.e(pdqppqb.pbpdpdp, "writeAcl deviceController is null.");
                        IThingResultCallback iThingResultCallback2 = pqdbppq.this.pdqppqb;
                        if (iThingResultCallback2 != null) {
                            iThingResultCallback2.onError(MatterErrorCode.ERROR_CODE_DEVICE_CONTROLLER_UNINITIALIZED, "deviceController is null.");
                            return;
                        }
                        return;
                    }
                    int i = pqdbppq.this.bdpdqbp.isThingMatter() ? 64 : 4;
                    ArrayList<ChipStructs.AccessControlClusterAccessControlEntryStruct> arrayList = new ArrayList<>();
                    ArrayList arrayList2 = new ArrayList();
                    ArrayList arrayList3 = null;
                    int i2 = 0;
                    for (DeviceACLInfo deviceACLInfo : pqdbppq.this.bppdpdq) {
                        int i3 = deviceACLInfo.privilege;
                        List<Long> list = deviceACLInfo.subjects;
                        for (int i4 = 0; i4 < list.size(); i4++) {
                            if (i4 % i == 0) {
                                i2++;
                                if (i2 > 3) {
                                    L.w(pdqppqb.pbpdpdp, "ACL entry exhausted.");
                                    break;
                                } else {
                                    arrayList3 = new ArrayList();
                                    arrayList.add(new ChipStructs.AccessControlClusterAccessControlEntryStruct(Integer.valueOf(i3), 2, arrayList3, null, Optional.empty(), Integer.valueOf(this.bdpdqbp)));
                                }
                            }
                            Long l = list.get(i4);
                            arrayList3.add(l);
                            arrayList2.add(l);
                        }
                        if (i2 > 3) {
                            break;
                        }
                    }
                    if (!ThingMatterCredentials.INSTANCE.sessionExpired(j)) {
                        accessControlCluster.writeAclAttribute(new C0677bdpdqbp(arrayList2, accessControlCluster), arrayList);
                        return;
                    }
                    L.e(pdqppqb.pbpdpdp, "writeAclAttribute failed, session expired.");
                    IThingResultCallback iThingResultCallback3 = pqdbppq.this.pdqppqb;
                    if (iThingResultCallback3 != null) {
                        iThingResultCallback3.onError(MatterErrorCode.NO_CHIP_DEVICE, "session expired.");
                    }
                }
            }

            public bdpdqbp() {
            }

            @Override // chip.devicecontroller.ChipClusters.BaseAttributeCallback
            public void onError(Exception exc) {
                IThingResultCallback iThingResultCallback = pqdbppq.this.pdqppqb;
                if (iThingResultCallback != null) {
                    iThingResultCallback.onError(MatterErrorCode.ERROR_CODE_READ_ATTRIBUTE_FAILED, "Read fabric index failed.");
                }
            }

            @Override // chip.devicecontroller.ChipClusters.IntegerAttributeCallback
            public void onSuccess(int i) {
                com.thingclips.sdk.matter.presenter.bdpdqbp.pppbppp.bdpdqbp(pqdbppq.this.bdpdqbp.getFabricId(), pqdbppq.this.bdpdqbp.getNodeId(), new C0676bdpdqbp(i));
            }
        }

        public pqdbppq(ThingMatterDeviceBean thingMatterDeviceBean, IThingResultCallback iThingResultCallback, ArrayList arrayList) {
            this.bdpdqbp = thingMatterDeviceBean;
            this.pdqppqb = iThingResultCallback;
            this.bppdpdq = arrayList;
        }

        @Override // com.thingclips.sdk.matter.presenter.bdpdqbp.pbbppqb
        public void bdpdqbp(long j, @Nullable ChipClusters.OperationalCredentialsCluster operationalCredentialsCluster) {
            if (operationalCredentialsCluster != null) {
                operationalCredentialsCluster.readCurrentFabricIndexAttribute(new bdpdqbp());
            }
        }
    }

    public class qddqppb implements IThingMqttInterceptListener {
        public final /* synthetic */ IThingDevicePlugin bdpdqbp;

        public qddqppb(IThingDevicePlugin iThingDevicePlugin) {
            this.bdpdqbp = iThingDevicePlugin;
        }

        @Override // com.thingclips.smart.android.mqtt.IThingMqttInterceptListener
        public boolean onMessageIntercept(MqttMessageBean mqttMessageBean) {
            return false;
        }

        @Override // com.thingclips.smart.android.mqtt.IThingMqttRetainChannelListener
        public void onMessageReceived(MqttMessageBean mqttMessageBean) {
            JSONArray jSONArray;
            if (mqttMessageBean.getProtocol() != 23) {
                return;
            }
            JSONObject jSONObject = mqttMessageBean.getData().getJSONObject("data");
            if (TextUtils.equals(pdqppqb.dpdbqdp, jSONObject.getString("reqType"))) {
                L.i(pdqppqb.pbpdpdp, "notifyAccessControlList received : " + jSONObject);
                JSONObject jSONObject2 = jSONObject.getJSONObject("data");
                HashSet hashSet = new HashSet();
                String dataId = mqttMessageBean.getDataId();
                if (jSONObject2 == null || (jSONArray = jSONObject2.getJSONArray(com.thingclips.sdk.hardware.qbpppdb.qpppdqb.pppbppp)) == null) {
                    hashSet.add(dataId);
                } else {
                    for (int i = 0; i < jSONArray.size(); i++) {
                        DeviceRespBean subDev = this.bdpdqbp.getDevListCacheManager().getSubDev(dataId, jSONArray.getString(i));
                        if (subDev != null) {
                            hashSet.add(subDev.getDevId());
                        }
                    }
                }
                pdqppqb.this.bdpdqbp(hashSet, (IThingDataCallback<ArrayList<DeviceNodeBean>>) null);
            }
        }
    }

    public class qpppdqb implements qqdqqpd.bppdpdq {
        public qpppdqb() {
        }

        @Override // com.thingclips.sdk.matterlib.qqdqqpd.bppdpdq
        public void bdpdqbp() {
            L.i(pdqppqb.pbpdpdp, "operational discovery restarted.");
        }
    }

    public static class qqpddqd {
        public static final pdqppqb bdpdqbp = new pdqppqb();
    }

    public pdqppqb() {
        IThingDevicePlugin iThingDevicePlugin = (IThingDevicePlugin) PluginManager.service(IThingDevicePlugin.class);
        if (iThingDevicePlugin != null) {
            iThingDevicePlugin.getMqttChannelInstance().registerMqttRetainChannelListener(new qddqppb(iThingDevicePlugin));
        }
        IThingDeviceListManager thingDeviceInstance = ModuleBusiness.INSTANCE.getThingDeviceInstance();
        if (thingDeviceInstance != null) {
            thingDeviceInstance.registerThingHardwareOnlineStatusListener(this);
        }
    }

    public static pdqppqb pdqppqb() {
        return qqpddqd.bdpdqbp;
    }

    public void bdpdqbp(IThingMatterDevicePlugin.DeviceControllerInitCallback deviceControllerInitCallback) {
        this.bppdpdq = deviceControllerInitCallback;
    }

    public long bppdpdq() {
        return this.pdqppqb;
    }

    @Override // com.thingclips.smart.sdk.api.IThingMatterFabricManager
    public boolean fabricExist(long j) {
        FabricInfo fabricInfoBdpdqbp = bdpdqbp(j);
        if (fabricInfoBdpdqbp == null || !qbbdpbq.pppbppp(fabricInfoBdpdqbp.noc)) {
            L.i(pbpdpdp, "the cert is empty or the validity is out of date.");
            return false;
        }
        bdpdqbp(fabricInfoBdpdqbp, (IThingDataCallback<OpenFabricInfo>) null, (OpenFabricInfo) null);
        return true;
    }

    @Override // com.thingclips.smart.sdk.api.IThingMatterFabricManager
    public void getDevicesFabricNodes(Set<String> set, IThingDataCallback<ArrayList<DeviceNodeBean>> iThingDataCallback) {
        L.i(pbpdpdp, "getDevicesFabricNodes devIds: " + set);
        ThingMatterDeviceConnectManager thingMatterDeviceConnectManager = ThingMatterDeviceConnectManager.INSTANCE;
        thingMatterDeviceConnectManager.restartDiscovery(new qpppdqb());
        GatewayOnlineStatusMonitor.INSTANCE.clear();
        thingMatterDeviceConnectManager.clearOperationalDevice();
        bdpdqbp(set, iThingDataCallback);
    }

    @Override // com.thingclips.smart.sdk.api.IThingMatterFabricManager
    public void initFabric(Context context, long j, IThingDataCallback<OpenFabricInfo> iThingDataCallback) {
        x79.a(j, "initFabric start, gid: ", pbpdpdp);
        if (j == 0) {
            if (iThingDataCallback != null) {
                iThingDataCallback.bdpdqbp(MatterErrorCode.ERROR_CODE_ILLEGAL_ARGUMENT, "gid is 0.");
                return;
            }
            return;
        }
        OpenFabricInfo openFabricInfo = this.pbddddb;
        if (j == this.qpppdqb && openFabricInfo != null && bpbbqdb.qpppdqb().dpdbqdp()) {
            L.i(pbpdpdp, "initFabric already initialized, skip. gid: " + j);
            bdpdqbp();
            if (iThingDataCallback != null) {
                iThingDataCallback.pdqppqb(openFabricInfo);
                return;
            }
            return;
        }
        if (this.pppbppp) {
            L.i(pbpdpdp, "initFabric is running, please wait.");
            if (iThingDataCallback != null) {
                this.pbbppqb.add(iThingDataCallback);
                return;
            }
            return;
        }
        this.pppbppp = true;
        pbbppqb pbbppqbVar = new pbbppqb(j, iThingDataCallback);
        FabricInfo fabricInfoBdpdqbp = bdpdqbp(j);
        if (fabricInfoBdpdqbp == null || !qbbdpbq.pppbppp(fabricInfoBdpdqbp.rcac)) {
            L.i(pbpdpdp, "init fabric from cloud");
            bdpdqbp(j, pbbppqbVar);
        } else {
            L.i(pbpdpdp, "init fabric from storage.");
            OpenFabricInfo openFabricInfo2 = new OpenFabricInfo();
            openFabricInfo2.fabricId = fabricInfoBdpdqbp.fabricId;
            openFabricInfo2.nodeId = fabricInfoBdpdqbp.nodeId;
            openFabricInfo2.gid = j;
            bdpdqbp(fabricInfoBdpdqbp, pbbppqbVar, openFabricInfo2);
        }
        bdpdqbp();
    }

    @Override // com.thingclips.smart.sdk.api.IThingMatterFabricManager
    public void loadDeviceFabricNodesFormStorage(Set<String> set, IThingDataCallback<ArrayList<DeviceNodeBean>> iThingDataCallback) {
        ThingExecutor.getInstance().excutorCallerRunsPolicy(new pbpdpdp(set, iThingDataCallback));
    }

    @Override // com.thingclips.smart.sdk.api.IThingMatterFabricManager
    public void notifyAccessControlList(String str, IThingResultCallback<Boolean> iThingResultCallback) {
        L.i(pbpdpdp, "notifyAccessControlList devId: " + str);
        IThingDevicePlugin iThingDevicePlugin = (IThingDevicePlugin) PluginManager.service(IThingDevicePlugin.class);
        if (iThingDevicePlugin != null) {
            DeviceBean dev2 = iThingDevicePlugin.getDevListCacheManager().getDev(str);
            if (dev2 == null) {
                if (iThingResultCallback != null) {
                    iThingResultCallback.onError(MatterErrorCode.ERROR_CODE_NOTIFY_ACL_FAILED, "DeviceBean is empty.");
                    return;
                }
                return;
            }
            if (!dev2.isCloudOnline()) {
                if (iThingResultCallback != null) {
                    iThingResultCallback.onError(MatterErrorCode.ERROR_CODE_DEVICE_OFFLINE, "Device is offline.");
                    return;
                }
                return;
            }
            HashMap<String, Object> mapB = ta3.b("reqType", dpdbqdp);
            String communicationId = dev2.getCommunicationId();
            HashMap map = new HashMap();
            if (!TextUtils.isEmpty(communicationId) && !TextUtils.equals(communicationId, str)) {
                ArrayList arrayList = new ArrayList();
                arrayList.add(dev2.getNodeId());
                map.put(com.thingclips.sdk.hardware.qbpppdb.qpppdqb.pppbppp, arrayList);
                str = communicationId;
            }
            map.put("channel", 1);
            mapB.put("data", map);
            L.i(pbpdpdp, "notifyAccessControlList start send: " + mapB);
            iThingDevicePlugin.getMqttChannelInstance().sendDeviceMqttMessage(str, mapB, 22, new dpdbqdp(iThingResultCallback));
        }
    }

    @Override // com.thingclips.smart.interior.device.IThingHardwareOnlineStatusListener
    public void onDeviceOnlineStatusUpdate(HgwBean hgwBean, boolean z) {
        StringBuilder sb = new StringBuilder("device online status update gwId is: ");
        oy8.a(sb, hgwBean.gwId, " ,is online ", z, " , proAbility ");
        ec5.a(pbpdpdp, hgwBean.proAbility, sb);
        if ((hgwBean.proAbility & 1) > 0) {
            if (!z) {
                ThingGatewayProxyController.INSTANCE.clearCacheData();
                return;
            }
            IThingHardwarePlugin iThingHardwarePlugin = (IThingHardwarePlugin) PluginManager.service(IThingHardwarePlugin.class);
            if (iThingHardwarePlugin != null && iThingHardwarePlugin.getHardwareInstance().getDevId(hgwBean.getGwId()) == null) {
                iThingHardwarePlugin.getHardwareInstance().putHgwBean(hgwBean.getGwId(), hgwBean);
            }
            DatasetManagerInstance.INSTANCE.saveDataset(hgwBean.gwId);
            ThingGatewayProxyController.INSTANCE.readGatewayProxyDevices(hgwBean.gwId);
        }
    }

    public void qddqppb() {
        this.qpppdqb = 0L;
        this.pbddddb = null;
        if (this.pdqppqb == 0) {
            L.i(pbpdpdp, "Matter plugin is not initialized, needn't destroy.");
            return;
        }
        L.i(pbpdpdp, "Matter plugin onDestroy");
        this.pdqppqb = 0L;
        ThingMatterDeviceConnectManager.INSTANCE.onDestroy();
        com.thingclips.sdk.matter.presenter.bdpdqbp.pppbppp.bdpdqbp();
    }

    @Override // com.thingclips.smart.sdk.api.IThingMatterFabricManager
    public void writeAccessControlList(String str, IThingResultCallback<Boolean> iThingResultCallback) {
        L.i(pbpdpdp, "writeAccessControlList devId: " + str);
        ThingMatterDeviceBean matterDeviceBean = bqpqpqb.bdpdqbp().getMatterDeviceBean(str);
        if (matterDeviceBean == null) {
            L.e(pbpdpdp, "writeAccessControlList matterDeviceBean is empty.");
            if (iThingResultCallback != null) {
                iThingResultCallback.onError(MatterErrorCode.ERROR_CODE_DEVICE_NODES_EMPTY, "MatterDeviceBean is empty.");
                return;
            }
            return;
        }
        if (ThingMatterDeviceConnectManager.INSTANCE.isOnline(str)) {
            this.bdpdqbp.qddqppb(str, new pbpdbqp(matterDeviceBean, iThingResultCallback));
            return;
        }
        lka.a("writeAccessControlList device is offline: ", str, pbpdpdp);
        if (iThingResultCallback != null) {
            iThingResultCallback.onError(MatterErrorCode.ERROR_CODE_DEVICE_OFFLINE, "Device is offline.");
        }
    }

    public final void bdpdqbp(long j, IThingDataCallback<OpenFabricInfo> iThingDataCallback) {
        try {
            byte[] publicKey = OperationalKeypairDelegate.INSTANCE.getPublicKey();
            if (publicKey == null) {
                L.e(pbpdpdp, "initFabricFormCloud publicKey is empty.");
                iThingDataCallback.bdpdqbp(MatterErrorCode.ERROR_CODE_LOCAL_EXCEPTION, "getPublicKey failed.");
            } else {
                this.bdpdqbp.bdpdqbp(j, Base64.encodeToString(publicKey, 2), new pppbppp(iThingDataCallback, j));
            }
        } catch (KeypairDelegate.KeypairException e) {
            L.e(pbpdpdp, "initFabricFormCloud getPublicKey failed.", e);
            iThingDataCallback.bdpdqbp(MatterErrorCode.ERROR_CODE_LOCAL_EXCEPTION, "getPublicKey failed.");
        }
    }

    public void pdqppqb(String str) {
        HashSet hashSet = new HashSet();
        hashSet.add(str);
        bdpdqbp(hashSet, (IThingDataCallback<ArrayList<DeviceNodeBean>>) null);
    }

    public final void pdqppqb(DeviceNodeBean deviceNodeBean) {
        String str = deviceNodeBean.devId;
        DeviceRespBean deviceRespBean = ModuleBusiness.INSTANCE.getDeviceRespBean(str);
        if (deviceRespBean == null) {
            L.e(pbpdpdp, "prepareSharedDeviceConnection deviceRespBean is null.");
            return;
        }
        FabricInfo fabricInfoBdpdqbp = bdpdqbp(str);
        if (fabricInfoBdpdqbp != null && qbbdpbq.pppbppp(fabricInfoBdpdqbp.noc)) {
            bdpdqbp(deviceNodeBean, fabricInfoBdpdqbp);
            return;
        }
        long j = TextUtils.isDigitsOnly(deviceRespBean.getOwnerId()) ? Long.parseLong(deviceRespBean.getOwnerId()) : 0L;
        try {
            byte[] publicKey = OperationalKeypairDelegate.INSTANCE.getPublicKey();
            if (publicKey == null) {
                L.e(pbpdpdp, "generateNocChain publicKey is empty.");
            } else {
                this.bdpdqbp.pdqppqb(str, Base64.encodeToString(publicKey, 2), new bdpdqbp(j, str, deviceNodeBean));
            }
        } catch (Exception e) {
            L.e(pbpdpdp, "generateNocChain errorMessage" + e, e);
        }
    }

    public final void bdpdqbp() {
        NsdResolver.qpppdqb().bdpdqbp(ThingBaseSdk.getApplication());
        ThingMatterDeviceConnectManager.INSTANCE.init();
    }

    public final void bdpdqbp(Set<String> set) {
        CopyOnWriteArraySet copyOnWriteArraySet = new CopyOnWriteArraySet();
        Iterator<String> it = set.iterator();
        while (it.hasNext()) {
            DeviceRespBean deviceRespBean = ModuleBusiness.INSTANCE.getDeviceRespBean(it.next());
            if (deviceRespBean != null) {
                copyOnWriteArraySet.add(deviceRespBean.getProductId());
            }
        }
        EngineFileCacheManager.INSTANCE.checkDpFile(copyOnWriteArraySet);
    }

    public void bdpdqbp(Set<String> set, IThingDataCallback<ArrayList<DeviceNodeBean>> iThingDataCallback) {
        if (set == null || set.isEmpty()) {
            if (iThingDataCallback != null) {
                L.w(pbpdpdp, "device id set is empty.");
                iThingDataCallback.bdpdqbp(MatterErrorCode.ERROR_CODE_ILLEGAL_ARGUMENT, "device id set is empty.");
                return;
            }
            return;
        }
        bdpdqbp(set);
        pbddddb pbddddbVar = new pbddddb(iThingDataCallback, set);
        ArrayList arrayList = new ArrayList(set);
        int i = 0;
        while (i < set.size()) {
            int i2 = i + 20;
            this.bdpdqbp.bdpdqbp(new HashSet(arrayList.subList(i, i2 > set.size() ? set.size() : i2)), pbddddbVar);
            i = i2;
        }
    }

    public final void bdpdqbp(ArrayList<DeviceACLInfo> arrayList, ThingMatterDeviceBean thingMatterDeviceBean, IThingResultCallback<Boolean> iThingResultCallback) {
        com.thingclips.sdk.matter.presenter.bdpdqbp.pppbppp.pppbppp(thingMatterDeviceBean.getFabricId(), thingMatterDeviceBean.getNodeId(), new pqdbppq(thingMatterDeviceBean, iThingResultCallback, arrayList));
    }

    public final void bdpdqbp(ArrayList<DeviceNodeBean> arrayList) {
        if (this.pdqppqb == 0) {
            L.e(pbpdpdp, "Main fabric not initialize.");
            return;
        }
        for (DeviceNodeBean deviceNodeBean : arrayList) {
            ThingMatterDeviceBean thingMatterDeviceBean = new ThingMatterDeviceBean();
            thingMatterDeviceBean.setFabricId(deviceNodeBean.fabricId);
            String str = deviceNodeBean.devId;
            thingMatterDeviceBean.setDevId(str);
            thingMatterDeviceBean.setNodeId(deviceNodeBean.nodeId);
            ModuleBusiness moduleBusiness = ModuleBusiness.INSTANCE;
            DeviceRespBean deviceRespBean = moduleBusiness.getDeviceRespBean(str);
            if (deviceRespBean != null) {
                String productId = deviceRespBean.getProductId();
                thingMatterDeviceBean.setThingProductId(productId);
                DeviceRespBean.DeviceTopoMoudle deviceTopo = deviceRespBean.getDeviceTopo();
                thingMatterDeviceBean.setParentDevId(deviceTopo == null ? null : deviceTopo.getParentDevId());
                thingMatterDeviceBean.setMatterDevUuid(deviceRespBean.getUuid());
                thingMatterDeviceBean.setAccessType(deviceRespBean.getAccessType());
                thingMatterDeviceBean.setControl(deviceNodeBean.control);
                thingMatterDeviceBean.setCloudOnline(deviceRespBean.isCloudOnline());
                bqpqpqb.bdpdqbp().addMatterDevice(thingMatterDeviceBean);
                EngineFileCacheManager.INSTANCE.checkFile(thingMatterDeviceBean.getThingProductId());
                if (qbbdpbq.pdqppqb(deviceRespBean)) {
                    bdpdqbp(deviceRespBean);
                }
                if (deviceTopo != null && !TextUtils.isEmpty(deviceTopo.getParentDevId()) && moduleBusiness.isLowPower(productId)) {
                    lka.a("Low power device, skip. devId: ", str, pbpdpdp);
                } else {
                    DeviceRespBean.CommunicationModule communication = deviceRespBean.getCommunication();
                    if (!TextUtils.isEmpty(communication.getCommunicationNode()) && !TextUtils.equals(communication.getCommunicationNode(), deviceRespBean.getDevId())) {
                        thingMatterDeviceBean.setBelongGateway(true);
                        DeviceRespBean deviceRespBean2 = moduleBusiness.getDeviceRespBean(communication.getCommunicationNode());
                        if (deviceRespBean2 != null && !deviceRespBean2.isCloudOnline()) {
                            deviceRespBean2.getDevId();
                            bdpdqbp(deviceNodeBean, thingMatterDeviceBean);
                        } else if (deviceRespBean2 != null && deviceNodeBean.control && deviceRespBean.isTripartiteMatter()) {
                            deviceRespBean2.getDevId();
                            GatewayOnlineStatusMonitor.INSTANCE.addToMonitor(deviceRespBean2.getDevId(), str);
                        }
                    } else {
                        lka.a("The device not a sub-device, should connect. devId: ", str, pbpdpdp);
                        bdpdqbp(deviceNodeBean, thingMatterDeviceBean);
                    }
                    if (moduleBusiness.isThingGateway(deviceRespBean)) {
                        DatasetManagerInstance.INSTANCE.saveGatewayId(thingMatterDeviceBean.getFabricId(), str);
                        ThingGatewayProxyController.INSTANCE.readGatewayProxyDevices(deviceRespBean.getDevId());
                    }
                    ThingMatterController thingMatterController = ThingMatterController.INSTANCE;
                    thingMatterController.setProductJson(productId);
                    thingMatterController.queryAllAttributes(deviceRespBean);
                }
            }
        }
        ThingMatterDeviceConnectManager thingMatterDeviceConnectManager = ThingMatterDeviceConnectManager.INSTANCE;
        thingMatterDeviceConnectManager.prewarmOperationalResolveCache();
        thingMatterDeviceConnectManager.resolveAllDevice();
    }

    public class bdpdqbp implements IThingDataCallback<FabricInfo> {
        public final /* synthetic */ long bdpdqbp;
        public final /* synthetic */ DeviceNodeBean bppdpdq;
        public final /* synthetic */ String pdqppqb;

        public bdpdqbp(long j, String str, DeviceNodeBean deviceNodeBean) {
            this.bdpdqbp = j;
            this.pdqppqb = str;
            this.bppdpdq = deviceNodeBean;
        }

        @Override // com.thingclips.smart.sdk.api.IThingDataCallback
        /* JADX INFO: renamed from: bdpdqbp, reason: merged with bridge method [inline-methods] */
        public void pdqppqb(FabricInfo fabricInfo) {
            fabricInfo.ownerId = this.bdpdqbp;
            pdqppqb.this.bdpdqbp(this.pdqppqb, fabricInfo);
            pdqppqb.this.bdpdqbp(this.bppdpdq, fabricInfo);
        }

        @Override // com.thingclips.smart.sdk.api.IThingDataCallback
        /* JADX INFO: renamed from: onError */
        public void bdpdqbp(String str, String str2) {
        }
    }

    public final void bdpdqbp(DeviceRespBean deviceRespBean) {
        L.i(pbpdpdp, "checkMatterEngineFiles gatewayDevice: " + deviceRespBean.getDevId());
        Map<String, DeviceRespBean> subBridgedMatterDevices = ModuleBusiness.INSTANCE.getSubBridgedMatterDevices(deviceRespBean.getDevId());
        if (subBridgedMatterDevices != null) {
            for (DeviceRespBean deviceRespBean2 : subBridgedMatterDevices.values()) {
                if (qbbdpbq.bppdpdq(deviceRespBean2)) {
                    String productId = deviceRespBean2.getProductId();
                    EngineFileCacheManager.INSTANCE.checkFile(productId);
                    ThingMatterController.INSTANCE.setProductJson(productId);
                    L.i(pbpdpdp, "checkMatterEngineFiles productId: " + productId);
                }
            }
            return;
        }
        L.w(pbpdpdp, "checkMatterEngineFiles subDeviceRespBeanMap is null.");
    }

    public void bdpdqbp(DeviceBean deviceBean, ThingMatterDeviceBean thingMatterDeviceBean) {
        String devId = deviceBean.getDevId();
        thingMatterDeviceBean.setDevId(devId);
        thingMatterDeviceBean.setAccessType(deviceBean.getAccessType());
        thingMatterDeviceBean.setMatterDevUuid(deviceBean.getUuid());
        thingMatterDeviceBean.setThingProductId(deviceBean.getProductId());
        thingMatterDeviceBean.setControl(true);
        bdpdqbp(thingMatterDeviceBean);
        pdqppqb(devId);
    }

    public void bdpdqbp(ThingMatterDeviceBean thingMatterDeviceBean) {
        EngineFileCacheManager.INSTANCE.checkFile(thingMatterDeviceBean.getThingProductId());
        bqpqpqb.bdpdqbp().addMatterDevice(thingMatterDeviceBean);
        ThingMatterDeviceConnectManager.INSTANCE.addOperationalDevice(thingMatterDeviceBean.getFabricId(), thingMatterDeviceBean.getNodeId(), thingMatterDeviceBean.getDevId());
    }

    public final void bdpdqbp(DeviceNodeBean deviceNodeBean, ThingMatterDeviceBean thingMatterDeviceBean) {
        String devId = thingMatterDeviceBean.getDevId();
        long jQddqppb = bpbbqdb.qpppdqb().qddqppb();
        if (jQddqppb != 0 && jQddqppb == deviceNodeBean.nodeId) {
            zna.b(deviceNodeBean.nodeId, pbpdpdp, lwa.a("device is being commissioned, skip operational connect to avoid CASE race. devId: ", devId, ", nodeId: "));
            return;
        }
        if (deviceNodeBean.fabricId == this.pdqppqb) {
            if (deviceNodeBean.control) {
                L.i(pbpdpdp, "start matter device connect: " + devId);
                bdpdqbp(deviceNodeBean);
                return;
            }
            if (thingMatterDeviceBean.isCloudOnline()) {
                lka.a("Device does not have access. devId = ", devId, pbpdpdp);
                notifyAccessControlList(devId, null);
                return;
            } else {
                vx8.a("Device does not have access. devId = ", devId, pbpdpdp);
                return;
            }
        }
        if (deviceNodeBean.control) {
            L.i(pbpdpdp, "start matter share device connect: " + devId);
            pdqppqb(deviceNodeBean);
            return;
        }
        if (thingMatterDeviceBean.isCloudOnline()) {
            lka.a("Device does not have access. devId = ", devId, pbpdpdp);
            notifyAccessControlList(devId, null);
        } else {
            vx8.a("Device does not have access. devId = ", devId, pbpdpdp);
        }
    }

    public final void bdpdqbp(DeviceNodeBean deviceNodeBean) {
        long jBdpdqbp = bpbbqdb.qpppdqb().bdpdqbp(deviceNodeBean.fabricId);
        if (jBdpdqbp == 0) {
            L.w(pbpdpdp, "this fabric not initialed: " + deviceNodeBean);
            this.qddqppb.put(deviceNodeBean.devId, deviceNodeBean);
            return;
        }
        bdpdqbp(deviceNodeBean, jBdpdqbp);
    }

    public final void bdpdqbp(DeviceNodeBean deviceNodeBean, long j) {
        ThingMatterDeviceConnectManager.INSTANCE.addOperationalDevice(String.format("%16x-%16x", Long.valueOf(j), Long.valueOf(deviceNodeBean.nodeId)).replace(" ", "0").toUpperCase(), deviceNodeBean.devId);
    }

    public final void bdpdqbp(long j, FabricInfo fabricInfo) {
        if (fabricInfo != null) {
            ddbdqbd.pdqppqb(lh7.a(j, pbpdbqp), JSON.toJSONString(fabricInfo));
        }
    }

    public final void bdpdqbp(String str, FabricInfo fabricInfo) {
        if (fabricInfo != null) {
            ddbdqbd.pdqppqb(rm5.a(pbpdbqp, str), JSON.toJSONString(fabricInfo));
        }
    }

    public final FabricInfo bdpdqbp(long j) {
        String strBdpdqbp = ddbdqbd.bdpdqbp(pbpdbqp + j);
        if (TextUtils.isEmpty(strBdpdqbp)) {
            return null;
        }
        return (FabricInfo) JSON.parseObject(strBdpdqbp, FabricInfo.class);
    }

    public final FabricInfo bdpdqbp(String str) {
        String strBdpdqbp = ddbdqbd.bdpdqbp(pbpdbqp + str);
        if (TextUtils.isEmpty(strBdpdqbp)) {
            return null;
        }
        return (FabricInfo) JSON.parseObject(strBdpdqbp, FabricInfo.class);
    }

    public final void bdpdqbp(DeviceNodeBean deviceNodeBean, FabricInfo fabricInfo) {
        ThingExecutor.getInstance().excutorCallerRunsPolicy(new RunnableC0675pdqppqb(fabricInfo, deviceNodeBean));
    }

    public final void bdpdqbp(FabricInfo fabricInfo, IThingDataCallback<OpenFabricInfo> iThingDataCallback, OpenFabricInfo openFabricInfo) {
        this.pdqppqb = fabricInfo.fabricId;
        ThingExecutor.getInstance().executeSingleThread(new bppdpdq(fabricInfo, iThingDataCallback, openFabricInfo));
    }
}
