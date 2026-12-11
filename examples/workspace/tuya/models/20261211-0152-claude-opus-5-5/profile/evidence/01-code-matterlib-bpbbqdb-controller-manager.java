package com.thingclips.sdk.matterlib;

import android.app.Application;
import android.content.Context;
import android.text.TextUtils;
import android.util.Base64;
import androidx.annotation.NonNull;
import androidx.annotation.Nullable;
import chip.devicecontroller.ChipDeviceController;
import chip.devicecontroller.ChipDeviceControllerException;
import chip.devicecontroller.ControllerParams;
import chip.platform.AndroidBleManager;
import chip.platform.AndroidChipPlatform;
import chip.platform.AndroidNfcCommissioningManager;
import chip.platform.ChipMdnsCallbackImpl;
import chip.platform.DiagnosticDataProviderImpl;
import chip.platform.PreferencesConfigurationManager;
import com.thingclips.sdk.matter.api.IThingMatterDeviceControllerManager;
import com.thingclips.sdk.matter.bean.FabricInfo;
import com.thingclips.sdk.matter.discover.NsdManagerInstance;
import com.thingclips.sdk.matter.discover.nsd.NsdResolver;
import com.thingclips.sdk.matter.presenter.MatterNocChainIssuer;
import com.thingclips.sdk.matter.util.OperationalKeypairDelegate;
import com.thingclips.smart.android.base.ThingSmartSdk;
import com.thingclips.smart.android.common.utils.L;
import com.thingclips.smart.sdk.ThingBaseSdk;
import com.thingclips.smart.sdk.bean.DiscoveryResult;
import com.thingclips.smart.sdk.enums.MatterDeviceTypeEnum;
import defpackage.kea;
import defpackage.tf7;
import java.security.SecureRandom;
import java.util.Iterator;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.atomic.AtomicBoolean;

/* JADX INFO: loaded from: classes10.dex */
public class bpbbqdb implements IThingMatterDeviceControllerManager {
    public static final int pbbppqb = 180;
    public static final long pbddddb = 11;
    public static volatile AndroidNfcCommissioningManager pbpdbqp = null;
    public static AndroidChipPlatform pbpdpdp = null;
    public static final String pppbppp = "thing_matter  _ChipDeviceControllerManager";
    public static final int pqdbppq = 4701;
    public static final String qpppdqb = "CHIP Error 0x0000000B";
    public FabricInfo pdqppqb;
    public static final byte[] dpdbqdp = {116, 104, 105, 110, 103, 99, 108, 105, 112, 115, 109, 97, 116, 116, 101, 114};
    public static volatile boolean qqpddqd = false;
    public long bppdpdq = 0;
    public final AtomicBoolean qddqppb = new AtomicBoolean(false);
    public Map<Long, bdpdqbp> bdpdqbp = new ConcurrentHashMap();

    public static class bdpdqbp {
        public boolean bdpdqbp;
        public ChipDeviceController bppdpdq;
        public long pdqppqb;
        public volatile boolean qddqppb;

        public bdpdqbp(boolean z, long j, ChipDeviceController chipDeviceController) {
            this.bdpdqbp = z;
            this.pdqppqb = j;
            this.bppdpdq = chipDeviceController;
        }
    }

    public static class pdqppqb {
        public static bpbbqdb bdpdqbp = new bpbbqdb();
    }

    public bpbbqdb() {
        bdpdqbp(ThingSmartSdk.getApplication());
    }

    public static bpbbqdb qpppdqb() {
        return pdqppqb.bdpdqbp;
    }

    public long bdpdqbp(long j) {
        bdpdqbp bdpdqbpVar = this.bdpdqbp.get(Long.valueOf(j));
        if (bdpdqbpVar != null) {
            return bdpdqbpVar.pdqppqb;
        }
        return 0L;
    }

    public void bpbbqdb() {
        Map<Long, bdpdqbp> map = this.bdpdqbp;
        if (map != null && !map.isEmpty()) {
            Iterator<Map.Entry<Long, bdpdqbp>> it = this.bdpdqbp.entrySet().iterator();
            while (it.hasNext()) {
                try {
                    ChipDeviceController chipDeviceController = it.next().getValue().bppdpdq;
                    chipDeviceController.shutdownCommissioning();
                    qbpppdb.bdpdqbp().pdqppqb(chipDeviceController);
                } catch (Throwable unused) {
                }
            }
            this.bdpdqbp.clear();
        }
        this.pdqppqb = null;
    }

    public final void bppdpdq(FabricInfo fabricInfo) {
        try {
            this.pdqppqb = fabricInfo;
            long j = fabricInfo.fabricId;
            L.i(pppbppp, "Create main controller fabricId is: " + j + " ,nodeId is: " + fabricInfo.nodeId);
            bdpdqbp bdpdqbpVar = this.bdpdqbp.get(Long.valueOf(j));
            if (bdpdqbpVar != null && bdpdqbpVar.bdpdqbp) {
                this.bdpdqbp.remove(Long.valueOf(j));
                bdpdqbpVar = null;
            }
            if (bdpdqbpVar != null) {
                L.i(pppbppp, "Main Controller already created.");
                return;
            }
            ChipDeviceController chipDeviceControllerPdqppqb = pdqppqb(fabricInfo);
            if (chipDeviceControllerPdqppqb == null) {
                L.e(pppbppp, "Create main controller failed.");
                return;
            }
            chipDeviceControllerPdqppqb.setNOCChainIssuer(MatterNocChainIssuer.INSTANCE);
            chipDeviceControllerPdqppqb.setAttestationTrustStoreDelegate(new pbqpqdq(chipDeviceControllerPdqppqb));
            this.bdpdqbp.put(Long.valueOf(j), new bdpdqbp(false, chipDeviceControllerPdqppqb.getCompressedFabricId(), chipDeviceControllerPdqppqb));
            L.i(pppbppp, "Main Controller create success.");
        } catch (Throwable th) {
            kea.a("Create main device controller exception", pppbppp, th);
        }
    }

    public boolean dpdbqdp() {
        bdpdqbp bdpdqbpVar;
        FabricInfo fabricInfo = this.pdqppqb;
        return (fabricInfo == null || (bdpdqbpVar = this.bdpdqbp.get(Long.valueOf(fabricInfo.fabricId))) == null || bdpdqbpVar.qddqppb || bdpdqbpVar.bppdpdq == null) ? false : true;
    }

    @Override // com.thingclips.sdk.matter.api.IThingMatterDeviceControllerManager
    @Nullable
    public ChipDeviceController getDeviceController(long j) {
        bdpdqbp bdpdqbpVar = this.bdpdqbp.get(Long.valueOf(j));
        if (bdpdqbpVar != null) {
            return bdpdqbpVar.bppdpdq;
        }
        return null;
    }

    @Override // com.thingclips.sdk.matter.api.IThingMatterDeviceControllerManager
    @Nullable
    public synchronized ChipDeviceController getMainDeviceController() {
        bdpdqbp bdpdqbpVar;
        try {
            FabricInfo fabricInfo = this.pdqppqb;
            if (fabricInfo != null) {
                bdpdqbpVar = this.bdpdqbp.get(Long.valueOf(fabricInfo.fabricId));
                if (bdpdqbpVar != null && bdpdqbpVar.qddqppb) {
                    L.w(pppbppp, "getMainDeviceController: cached controller already released, recreate");
                    this.bdpdqbp.remove(Long.valueOf(this.pdqppqb.fabricId));
                    bdpdqbpVar = null;
                }
                if (bdpdqbpVar == null) {
                    bppdpdq(this.pdqppqb);
                    bdpdqbpVar = this.bdpdqbp.get(Long.valueOf(this.pdqppqb.fabricId));
                }
            } else {
                L.e(pppbppp, "Must initialize first.");
                bdpdqbpVar = null;
            }
            if (bdpdqbpVar == null) {
                return null;
            }
            return bdpdqbpVar.bppdpdq;
        } catch (Throwable th) {
            throw th;
        }
    }

    public void pbbppqb(FabricInfo fabricInfo) {
        this.pdqppqb = fabricInfo;
    }

    public long pbddddb() {
        FabricInfo fabricInfo = this.pdqppqb;
        if (fabricInfo != null) {
            return fabricInfo.fabricId;
        }
        return 0L;
    }

    public AndroidNfcCommissioningManager pbpdbqp() {
        return pbpdbqp;
    }

    public long pbpdpdp() {
        FabricInfo fabricInfo = this.pdqppqb;
        if (fabricInfo != null) {
            return fabricInfo.nodeId;
        }
        return 0L;
    }

    public final ChipDeviceController pdqppqb(FabricInfo fabricInfo) {
        try {
            return bdpdqbp(fabricInfo);
        } catch (Throwable th) {
            if (!bdpdqbp(th)) {
                L.w(pppbppp, "Create ChipDeviceController failed.", th);
                return null;
            }
            L.w(pppbppp, "FabricTable is full, reset local Matter controller storage and retry once.", th);
            qqpdpbp();
            try {
                return bdpdqbp(fabricInfo);
            } catch (Throwable th2) {
                L.w(pppbppp, "Retry create ChipDeviceController failed after reset local Matter storage.", th2);
                return null;
            }
        }
    }

    public FabricInfo pppbppp() {
        return this.pdqppqb;
    }

    public boolean pqdbppq() {
        return this.qddqppb.get();
    }

    @NonNull
    public final void qddqppb(FabricInfo fabricInfo) {
        try {
            long j = fabricInfo.fabricId;
            L.i(pppbppp, "Create share controller, fabricId is: " + j + " ,nodeId is: " + fabricInfo.nodeId);
            ChipDeviceController chipDeviceControllerPdqppqb = pdqppqb(fabricInfo);
            if (chipDeviceControllerPdqppqb == null) {
                L.e(pppbppp, "Create share controller failed.");
                return;
            }
            chipDeviceControllerPdqppqb.setNOCChainIssuer(MatterNocChainIssuer.INSTANCE);
            chipDeviceControllerPdqppqb.setAttestationTrustStoreDelegate(new pbqpqdq(chipDeviceControllerPdqppqb));
            this.bdpdqbp.put(Long.valueOf(j), new bdpdqbp(true, chipDeviceControllerPdqppqb.getCompressedFabricId(), chipDeviceControllerPdqppqb));
            L.i(pppbppp, "Create share controller success.");
        } catch (Throwable th) {
            tf7.c("Create share device controller exception", pppbppp, th);
        }
    }

    public void qqpddqd() {
        this.qddqppb.set(true);
        L.i(pppbppp, "markCommissioningCancelled");
    }

    public final synchronized void qqpdpbp() {
        try {
            Map<Long, bdpdqbp> map = this.bdpdqbp;
            if (map != null && !map.isEmpty()) {
                Iterator<bdpdqbp> it = this.bdpdqbp.values().iterator();
                while (it.hasNext()) {
                    bdpdqbp(it.next());
                }
                this.bdpdqbp.clear();
            }
            pqdppqd.pdqppqb().bdpdqbp();
            pqdppqd.pdqppqb().qddqppb();
            this.bppdpdq = 0L;
        } catch (Throwable th) {
            throw th;
        }
    }

    public static int pbbppqb() {
        bppdpdq();
        return ThingBaseSdk.getFunCommonConfig().getMatterCSAVid(pqdbppq);
    }

    @Nullable
    public synchronized ChipDeviceController pppbppp(FabricInfo fabricInfo) {
        try {
            bdpdqbp bdpdqbpVar = this.bdpdqbp.get(Long.valueOf(fabricInfo.fabricId));
            if (bdpdqbpVar == null) {
                qddqppb(fabricInfo);
                bdpdqbpVar = this.bdpdqbp.get(Long.valueOf(fabricInfo.fabricId));
            }
            if (bdpdqbpVar == null) {
                return null;
            }
            return bdpdqbpVar.bppdpdq;
        } catch (Throwable th) {
            throw th;
        }
    }

    public final ChipDeviceController bdpdqbp(FabricInfo fabricInfo) {
        ControllerParams.Builder builderNewBuilder = ControllerParams.newBuilder();
        String str = fabricInfo.rcac;
        String str2 = fabricInfo.icac;
        String str3 = fabricInfo.noc;
        builderNewBuilder.setKeypairDelegate(OperationalKeypairDelegate.INSTANCE);
        builderNewBuilder.setRootCertificate(Base64.decode(str, 2));
        if (!TextUtils.isEmpty(str2)) {
            builderNewBuilder.setIntermediateCertificate(Base64.decode(str2, 2));
        }
        builderNewBuilder.setOperationalCertificate(Base64.decode(str3, 2));
        builderNewBuilder.setIpk(dpdbqdp);
        builderNewBuilder.setFabricId(fabricInfo.fabricId);
        builderNewBuilder.setAdminSubject(fabricInfo.nodeId);
        builderNewBuilder.setFailsafeTimerSeconds(180);
        builderNewBuilder.setControllerVendorId(pqdbppq);
        builderNewBuilder.setUdpListenPort(new SecureRandom().nextInt(10000) + 20000);
        return new ChipDeviceController(builderNewBuilder.build());
    }

    public long pdqppqb(long j) {
        if (getMainDeviceController() == null) {
            return 0L;
        }
        return getMainDeviceController().getDeviceBeingCommissionedPointer(j);
    }

    public void pdqppqb() {
        if (this.qddqppb.compareAndSet(true, false)) {
            L.i(pppbppp, "clearCommissioningCancelled");
        }
    }

    public long qddqppb() {
        return this.bppdpdq;
    }

    public final boolean bdpdqbp(Throwable th) {
        while (th != null) {
            if ((th instanceof ChipDeviceControllerException) && ((ChipDeviceControllerException) th).errorCode == 11) {
                return true;
            }
            String message = th.getMessage();
            if (!TextUtils.isEmpty(message) && message.contains(qpppdqb)) {
                return true;
            }
            th = th.getCause();
        }
        return false;
    }

    public static void bppdpdq() {
        if (qqpddqd) {
            return;
        }
        synchronized (bpbbqdb.class) {
            try {
                if (qqpddqd) {
                    return;
                }
                Application application = ThingBaseSdk.getApplication();
                if (application == null) {
                    return;
                }
                try {
                    int identifier = application.getResources().getIdentifier("csa_vid", "string", application.getPackageName());
                    if (identifier != 0) {
                        ThingBaseSdk.getFunCommonConfig().setMatterCSAVid(Integer.parseInt(application.getResources().getString(identifier)));
                    }
                } catch (NumberFormatException e) {
                    L.e("DeviceControllerManager", "parse csa_vid resource error", e);
                } catch (Throwable th) {
                    L.e("DeviceControllerManager", "load csa_vid resource error", th);
                }
                qqpddqd = true;
            } catch (Throwable th2) {
                throw th2;
            }
        }
    }

    public final void bdpdqbp(bdpdqbp bdpdqbpVar) {
        ChipDeviceController chipDeviceController;
        if (bdpdqbpVar == null || (chipDeviceController = bdpdqbpVar.bppdpdq) == null) {
            return;
        }
        try {
            chipDeviceController.shutdownCommissioning();
        } catch (Throwable unused) {
        }
    }

    public static int bdpdqbp(DiscoveryResult discoveryResult) {
        return (discoveryResult.featureInfo.msv >= 1 || discoveryResult.deviceType == MatterDeviceTypeEnum.THREAD || !discoveryResult.isThingMatter) ? pbbppqb() : pqdbppq;
    }

    public AndroidChipPlatform bdpdqbp(Context context) {
        if (pbpdpdp == null && context != null) {
            ChipDeviceController.loadJni();
            pbpdbqp = new AndroidNfcCommissioningManager();
            pbpdpdp = new AndroidChipPlatform(new AndroidBleManager(), pbpdbqp, pqdppqd.pdqppqb(), new PreferencesConfigurationManager(context), NsdResolver.qpppdqb(), NsdManagerInstance.INSTANCE.getNsdManagerServiceBrowser(context), new ChipMdnsCallbackImpl(), new DiagnosticDataProviderImpl(context));
        }
        return pbpdpdp;
    }

    public void bppdpdq(long j) {
        if (j != 0) {
            pdqppqb();
        }
        this.bppdpdq = j;
    }

    public void bdpdqbp() {
        bdpdqbp bdpdqbpVar;
        try {
            L.i(pppbppp, "clean  all session of controller.");
            FabricInfo fabricInfo = this.pdqppqb;
            if (fabricInfo != null && (bdpdqbpVar = this.bdpdqbp.get(Long.valueOf(fabricInfo.fabricId))) != null && !bdpdqbpVar.qddqppb) {
                if (this.bppdpdq != 0) {
                    L.w(pppbppp, "cleanSession skipped: commissioning still open, nodeId=" + this.bppdpdq);
                } else {
                    dqdbbqp.bppdpdq().qddqppb();
                    bdpdqbpVar.bppdpdq.cleanSession();
                }
                bdpdqbpVar.bppdpdq.closeBLEConnection();
            }
            L.i(pppbppp, "clean all session success.");
        } catch (Throwable th) {
            L.e(pppbppp, "clean all session failed.", th);
        }
    }

    public synchronized void bdpdqbp(String str) {
        FabricInfo fabricInfo = this.pdqppqb;
        if (fabricInfo == null) {
            L.w(pppbppp, "releaseMainController: no fabric, skip. reason=" + str);
            return;
        }
        bdpdqbp bdpdqbpVarRemove = this.bdpdqbp.remove(Long.valueOf(fabricInfo.fabricId));
        if (bdpdqbpVarRemove == null) {
            L.i(pppbppp, "releaseMainController: nothing to release. reason=" + str);
            return;
        }
        boolean z = bdpdqbpVarRemove.qddqppb;
        bdpdqbpVarRemove.qddqppb = true;
        L.i(pppbppp, "releaseMainController: reason=" + str + ", alreadyReleased=" + z);
        ChipDeviceController chipDeviceController = bdpdqbpVarRemove.bppdpdq;
        if (chipDeviceController != null) {
            if (!z) {
                try {
                    chipDeviceController.close();
                } catch (Throwable th) {
                    L.e(pppbppp, "releaseMainController: close failed", th);
                }
            }
            qbpppdb.bdpdqbp().pdqppqb(chipDeviceController);
        }
    }
}
