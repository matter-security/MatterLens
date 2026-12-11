package com.thingclips.sdk.matter.presenter;

import android.util.Base64;
import chip.devicecontroller.AttestationInfo;
import chip.devicecontroller.CSRInfo;
import chip.devicecontroller.ChipDeviceController;
import chip.devicecontroller.ControllerParams;
import com.thingclips.sdk.matter.bean.FabricInfo;
import com.thingclips.sdk.matter.config.MatterErrorCode;
import com.thingclips.sdk.matterlib.bpbbqdb;
import com.thingclips.sdk.matterlib.dqddqdp;
import com.thingclips.sdk.matterlib.pqpbdqq;
import com.thingclips.smart.android.common.utils.L;
import com.thingclips.smart.android.network.Business;
import com.thingclips.smart.android.network.http.BusinessResponse;
import defpackage.d7q;
import defpackage.lf8;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/* JADX INFO: loaded from: classes10.dex */
public enum MatterNocChainIssuer implements ChipDeviceController.NOCChainIssuer {
    INSTANCE;

    private static final ExecutorService NOC_ISSUE_EXECUTOR = Executors.newSingleThreadExecutor(new d7q(0));
    private static final String TAG = "thing_matter _MatterNocChainIssuer";
    private dqddqdp commissioner;
    private boolean shouldUseCat = false;
    private long[] cats = null;

    public class bdpdqbp implements Business.ResultListener<FabricInfo> {
        public final /* synthetic */ long bdpdqbp;
        public final /* synthetic */ bpbbqdb bppdpdq;
        public final /* synthetic */ String pdqppqb;

        public bdpdqbp(long j, String str, bpbbqdb bpbbqdbVar) {
            this.bdpdqbp = j;
            this.pdqppqb = str;
            this.bppdpdq = bpbbqdbVar;
        }

        @Override // com.thingclips.smart.android.network.Business.ResultListener
        /* JADX INFO: renamed from: bdpdqbp, reason: merged with bridge method [inline-methods] */
        public void onFailure(BusinessResponse businessResponse, FabricInfo fabricInfo, String str) {
            L.e(MatterNocChainIssuer.TAG, "[MatterNocChainIssuer] generateNoc failed");
            MatterNocChainIssuer.this.notifyError(businessResponse.getErrorMsg());
        }

        @Override // com.thingclips.smart.android.network.Business.ResultListener
        /* JADX INFO: renamed from: pdqppqb, reason: merged with bridge method [inline-methods] */
        public void onSuccess(BusinessResponse businessResponse, FabricInfo fabricInfo, String str) {
            byte[] bArrDecode = Base64.decode(fabricInfo.noc, 0);
            ControllerParams.Builder builderNewBuilder = ControllerParams.newBuilder();
            builderNewBuilder.setAdminSubject(this.bdpdqbp);
            builderNewBuilder.setRootCertificate(Base64.decode(this.pdqppqb, 0));
            builderNewBuilder.setOperationalCertificate(bArrDecode);
            builderNewBuilder.setIpk(bpbbqdb.dpdbqdp);
            builderNewBuilder.setIntermediateCertificate(new byte[0]);
            ChipDeviceController mainDeviceController = this.bppdpdq.getMainDeviceController();
            int length = bArrDecode.length;
            if (mainDeviceController == null) {
                L.e(MatterNocChainIssuer.TAG, "[MatterNocChainIssuer] ChipDeviceController is empty");
                MatterNocChainIssuer.this.notifyError("Device controller is empty.");
                return;
            }
            long jOnNOCChainGeneration = mainDeviceController.onNOCChainGeneration(builderNewBuilder.build());
            if (jOnNOCChainGeneration != 0) {
                L.e(MatterNocChainIssuer.TAG, "[MatterNocChainIssuer] ChipDeviceController onNOCChainGeneration failed: " + jOnNOCChainGeneration);
                MatterNocChainIssuer.this.notifyError("NOC chain generation failed.");
            }
        }
    }

    MatterNocChainIssuer() {
    }

    /* JADX INFO: Access modifiers changed from: private */
    /* JADX INFO: renamed from: generateNocChain, reason: merged with bridge method [inline-methods] */
    public void lambda$onNOCChainGenerationNeeded$1(long j, byte[] bArr, boolean z) {
        bpbbqdb bpbbqdbVarQpppdqb = bpbbqdb.qpppdqb();
        FabricInfo fabricInfoPppbppp = bpbbqdbVarQpppdqb.pppbppp();
        if (fabricInfoPppbppp == null) {
            L.e(TAG, "[MatterNocChainIssuer] current fabric info is null");
            notifyError("Current fabric info is null.");
        } else {
            String str = fabricInfoPppbppp.rcac;
            long j2 = fabricInfoPppbppp.nodeId;
            new pqpbdqq().bdpdqbp(fabricInfoPppbppp.ownerId, j, 1, Base64.encodeToString(bArr, 0), z, new bdpdqbp(j2, str, bpbbqdbVarQpppdqb));
        }
    }

    /* JADX INFO: Access modifiers changed from: private */
    public static /* synthetic */ Thread lambda$static$0(Runnable runnable) {
        return lf8.a(runnable, "ThingMatterNocIssuer", true);
    }

    /* JADX INFO: Access modifiers changed from: private */
    public void notifyError(String str) {
        dqddqdp dqddqdpVar = this.commissioner;
        if (dqddqdpVar != null) {
            dqddqdpVar.pdqppqb(MatterErrorCode.ERROR_CODE_GENERATE_NOC_CHAIN_ERROR, str);
        }
    }

    public long[] getCats() {
        return this.cats;
    }

    @Override // chip.devicecontroller.ChipDeviceController.NOCChainIssuer
    public void onNOCChainGenerationNeeded(CSRInfo cSRInfo, AttestationInfo attestationInfo) {
        L.i(TAG, "onNOCChainGenerationNeeded");
        final long jQddqppb = bpbbqdb.qpppdqb().qddqppb();
        if (jQddqppb == 0) {
            L.e(TAG, "[MatterNocChainIssuer] The current currentCommissioningNodeId is 0");
            notifyError("The current commission node id is 0.");
            return;
        }
        final byte[] csr = cSRInfo.getCSR();
        if (csr == null || csr.length == 0) {
            L.e(TAG, "[MatterNocChainIssuer] csr is empty");
            notifyError("The csr from device is empty.");
            return;
        }
        final boolean z = this.shouldUseCat;
        try {
            NOC_ISSUE_EXECUTOR.execute(new Runnable() { // from class: e7q
                @Override // java.lang.Runnable
                public final void run() {
                    this.f21083a.lambda$onNOCChainGenerationNeeded$1(jQddqppb, csr, z);
                }
            });
        } catch (Throwable th) {
            L.e(TAG, "[MatterNocChainIssuer] dispatch noc chain task failed", th);
            notifyError("Dispatch noc chain task failed: " + th);
        }
    }

    public void setCats(long[] jArr) {
        this.cats = jArr;
    }

    public void setCommissioner(dqddqdp dqddqdpVar) {
        this.commissioner = dqddqdpVar;
    }

    public void shouldNotUseCat() {
        this.shouldUseCat = false;
    }

    public void shouldUseCat() {
        this.shouldUseCat = true;
    }
}
