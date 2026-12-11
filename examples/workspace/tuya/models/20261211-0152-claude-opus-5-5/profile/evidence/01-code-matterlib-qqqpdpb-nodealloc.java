package com.thingclips.sdk.matterlib;

import com.alibaba.fastjson.JSON;
import com.thingclips.sdk.matter.bean.FabricInfo;
import com.thingclips.sdk.matter.config.MatterErrorCode;
import com.thingclips.sdk.matter.model.bean.DeviceACLInfo;
import com.thingclips.sdk.matter.model.bean.MatterNodeId;
import com.thingclips.sdk.matter.model.bean.ProductResult;
import com.thingclips.smart.android.base.ThingSmartSdk;
import com.thingclips.smart.android.common.utils.L;
import com.thingclips.smart.android.network.Business;
import com.thingclips.smart.android.network.http.BusinessResponse;
import com.thingclips.smart.home.sdk.callback.IThingResultCallback;
import com.thingclips.smart.sdk.api.IThingDataCallback;
import com.thingclips.smart.sdk.api.IThingMatterMultipleFabricDevice;
import com.thingclips.smart.sdk.bean.DeviceNodeBean;
import com.thingclips.smart.sdk.bean.DiscoveryResult;
import com.thingclips.smart.sdk.bean.MatterProductInfoBean;
import com.thingclips.smart.sdk.bean.OpenFabricInfo;
import com.thingclips.smart.sdk.bean.ProductCloudFileBean;
import com.thingclips.smart.sdk.bean.ThingMatterPairInfoBean;
import com.thingclips.smart.sdk.bean.ThingMatterProductInfoBean;
import com.thingclips.smart.sdk.bean.ThirdMatterActiveBean;
import com.thingclips.smart.sdk.bean.ThreadBleActiveBean;
import com.thingclips.smart.sdk.bean.UuidInfo;
import defpackage.vx8;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Set;

/* JADX INFO: loaded from: classes10.dex */
public class qqqpdpb {
    public static final String pdqppqb = "thing_matter MatterModel";
    public final pqpbdqq bdpdqbp = new pqpbdqq();

    public class bdpdqbp implements IThingDataCallback<OpenFabricInfo> {
        public final /* synthetic */ long bdpdqbp;
        public final /* synthetic */ String bppdpdq;
        public final /* synthetic */ IThingDataCallback pbbppqb;
        public final /* synthetic */ String pdqppqb;
        public final /* synthetic */ String pppbppp;
        public final /* synthetic */ String qddqppb;

        /* JADX INFO: renamed from: com.thingclips.sdk.matterlib.qqqpdpb$bdpdqbp$bdpdqbp, reason: collision with other inner class name */
        public class C0696bdpdqbp implements Business.ResultListener<MatterNodeId> {
            public C0696bdpdqbp() {
            }

            @Override // com.thingclips.smart.android.network.Business.ResultListener
            /* JADX INFO: renamed from: bdpdqbp, reason: merged with bridge method [inline-methods] */
            public void onFailure(BusinessResponse businessResponse, MatterNodeId matterNodeId, String str) {
                IThingDataCallback iThingDataCallback = bdpdqbp.this.pbbppqb;
                if (iThingDataCallback != null) {
                    iThingDataCallback.bdpdqbp(businessResponse.getErrorCode(), businessResponse.getErrorMsg());
                }
            }

            @Override // com.thingclips.smart.android.network.Business.ResultListener
            /* JADX INFO: renamed from: pdqppqb, reason: merged with bridge method [inline-methods] */
            public void onSuccess(BusinessResponse businessResponse, MatterNodeId matterNodeId, String str) {
                if (matterNodeId != null) {
                    bdpdqbp.this.pbbppqb.pdqppqb(matterNodeId);
                }
            }
        }

        public bdpdqbp(long j, String str, String str2, String str3, String str4, IThingDataCallback iThingDataCallback) {
            this.bdpdqbp = j;
            this.pdqppqb = str;
            this.bppdpdq = str2;
            this.qddqppb = str3;
            this.pppbppp = str4;
            this.pbbppqb = iThingDataCallback;
        }

        @Override // com.thingclips.smart.sdk.api.IThingDataCallback
        /* JADX INFO: renamed from: bdpdqbp, reason: merged with bridge method [inline-methods] */
        public void pdqppqb(OpenFabricInfo openFabricInfo) {
            L.i(qqqpdpb.pdqppqb, " init fabric success " + openFabricInfo);
            long j = this.bdpdqbp;
            qqqpdpb.this.bdpdqbp.bdpdqbp(j, this.pdqppqb, this.bppdpdq, this.qddqppb, j == 0 ? 1 : 0, null, this.pppbppp, new C0696bdpdqbp());
        }

        @Override // com.thingclips.smart.sdk.api.IThingDataCallback
        /* JADX INFO: renamed from: onError */
        public void bdpdqbp(String str, String str2) {
            vx8.a(" init fabric failed ", str2, qqqpdpb.pdqppqb);
            this.pbbppqb.bdpdqbp(str, str2);
        }
    }

    public class bpbbqdb implements Business.ResultListener<ArrayList<DeviceNodeBean>> {
        public final /* synthetic */ IThingDataCallback bdpdqbp;

        public bpbbqdb(IThingDataCallback iThingDataCallback) {
            this.bdpdqbp = iThingDataCallback;
        }

        @Override // com.thingclips.smart.android.network.Business.ResultListener
        /* JADX INFO: renamed from: bdpdqbp, reason: merged with bridge method [inline-methods] */
        public void onFailure(BusinessResponse businessResponse, ArrayList<DeviceNodeBean> arrayList, String str) {
            IThingDataCallback iThingDataCallback = this.bdpdqbp;
            if (iThingDataCallback != null) {
                iThingDataCallback.bdpdqbp(MatterErrorCode.ERROR_CODE_REQUEST_DEVICE_NODES_FAILED, businessResponse.getErrorMsg());
            }
        }

        @Override // com.thingclips.smart.android.network.Business.ResultListener
        /* JADX INFO: renamed from: pdqppqb, reason: merged with bridge method [inline-methods] */
        public void onSuccess(BusinessResponse businessResponse, ArrayList<DeviceNodeBean> arrayList, String str) {
            IThingDataCallback iThingDataCallback = this.bdpdqbp;
            if (iThingDataCallback != null) {
                iThingDataCallback.pdqppqb(arrayList);
            }
        }
    }

    public class bppdpdq implements Business.ResultListener<ArrayList<ProductCloudFileBean>> {
        public final /* synthetic */ IThingDataCallback bdpdqbp;

        public bppdpdq(IThingDataCallback iThingDataCallback) {
            this.bdpdqbp = iThingDataCallback;
        }

        @Override // com.thingclips.smart.android.network.Business.ResultListener
        /* JADX INFO: renamed from: bdpdqbp, reason: merged with bridge method [inline-methods] */
        public void onFailure(BusinessResponse businessResponse, ArrayList<ProductCloudFileBean> arrayList, String str) {
            IThingDataCallback iThingDataCallback = this.bdpdqbp;
            if (iThingDataCallback != null) {
                iThingDataCallback.bdpdqbp(businessResponse.getErrorCode(), businessResponse.getErrorMsg());
            }
        }

        @Override // com.thingclips.smart.android.network.Business.ResultListener
        /* JADX INFO: renamed from: pdqppqb, reason: merged with bridge method [inline-methods] */
        public void onSuccess(BusinessResponse businessResponse, ArrayList<ProductCloudFileBean> arrayList, String str) {
            IThingDataCallback iThingDataCallback = this.bdpdqbp;
            if (iThingDataCallback != null) {
                iThingDataCallback.pdqppqb(arrayList);
            }
        }
    }

    public class bqqppqq implements Business.ResultListener<Boolean> {
        public final /* synthetic */ IThingDataCallback bdpdqbp;

        public bqqppqq(IThingDataCallback iThingDataCallback) {
            this.bdpdqbp = iThingDataCallback;
        }

        @Override // com.thingclips.smart.android.network.Business.ResultListener
        /* JADX INFO: renamed from: bdpdqbp, reason: merged with bridge method [inline-methods] */
        public void onFailure(BusinessResponse businessResponse, Boolean bool, String str) {
            IThingDataCallback iThingDataCallback = this.bdpdqbp;
            if (iThingDataCallback != null) {
                iThingDataCallback.bdpdqbp(MatterErrorCode.ERROR_CODE_REQUEST_ACL_FAILED, businessResponse.getErrorMsg());
            }
        }

        @Override // com.thingclips.smart.android.network.Business.ResultListener
        /* JADX INFO: renamed from: pdqppqb, reason: merged with bridge method [inline-methods] */
        public void onSuccess(BusinessResponse businessResponse, Boolean bool, String str) {
            IThingDataCallback iThingDataCallback = this.bdpdqbp;
            if (iThingDataCallback != null) {
                iThingDataCallback.pdqppqb(bool);
            }
        }
    }

    public class dpdbqdp implements Business.ResultListener<FabricInfo> {
        public final /* synthetic */ IThingDataCallback bdpdqbp;

        public dpdbqdp(IThingDataCallback iThingDataCallback) {
            this.bdpdqbp = iThingDataCallback;
        }

        @Override // com.thingclips.smart.android.network.Business.ResultListener
        /* JADX INFO: renamed from: bdpdqbp, reason: merged with bridge method [inline-methods] */
        public void onFailure(BusinessResponse businessResponse, FabricInfo fabricInfo, String str) {
            IThingDataCallback iThingDataCallback = this.bdpdqbp;
            if (iThingDataCallback != null) {
                iThingDataCallback.bdpdqbp(MatterErrorCode.FETCH_FABRIC_FROM_CLOUD_FAILED, businessResponse.getErrorMsg());
            }
        }

        @Override // com.thingclips.smart.android.network.Business.ResultListener
        /* JADX INFO: renamed from: pdqppqb, reason: merged with bridge method [inline-methods] */
        public void onSuccess(BusinessResponse businessResponse, FabricInfo fabricInfo, String str) {
            IThingDataCallback iThingDataCallback = this.bdpdqbp;
            if (iThingDataCallback != null) {
                iThingDataCallback.pdqppqb(fabricInfo);
            }
        }
    }

    public class pbbppqb implements Business.ResultListener<ThreadBleActiveBean> {
        public final /* synthetic */ IThingDataCallback bdpdqbp;

        public pbbppqb(IThingDataCallback iThingDataCallback) {
            this.bdpdqbp = iThingDataCallback;
        }

        @Override // com.thingclips.smart.android.network.Business.ResultListener
        /* JADX INFO: renamed from: bdpdqbp, reason: merged with bridge method [inline-methods] */
        public void onFailure(BusinessResponse businessResponse, ThreadBleActiveBean threadBleActiveBean, String str) {
            IThingDataCallback iThingDataCallback = this.bdpdqbp;
            if (iThingDataCallback != null) {
                iThingDataCallback.bdpdqbp(businessResponse.getErrorCode(), businessResponse.getErrorMsg());
            }
        }

        @Override // com.thingclips.smart.android.network.Business.ResultListener
        /* JADX INFO: renamed from: pdqppqb, reason: merged with bridge method [inline-methods] */
        public void onSuccess(BusinessResponse businessResponse, ThreadBleActiveBean threadBleActiveBean, String str) {
            IThingDataCallback iThingDataCallback = this.bdpdqbp;
            if (iThingDataCallback != null) {
                iThingDataCallback.pdqppqb(threadBleActiveBean);
            }
        }
    }

    public class pbddddb implements Business.ResultListener<MatterProductInfoBean> {
        public final /* synthetic */ IThingResultCallback bdpdqbp;

        public pbddddb(IThingResultCallback iThingResultCallback) {
            this.bdpdqbp = iThingResultCallback;
        }

        @Override // com.thingclips.smart.android.network.Business.ResultListener
        /* JADX INFO: renamed from: bdpdqbp, reason: merged with bridge method [inline-methods] */
        public void onFailure(BusinessResponse businessResponse, MatterProductInfoBean matterProductInfoBean, String str) {
            L.w(qqqpdpb.pdqppqb, "check matter product info failed code is: " + businessResponse.getErrorCode() + " error message is: " + businessResponse.getErrorMsg());
            IThingResultCallback iThingResultCallback = this.bdpdqbp;
            if (iThingResultCallback != null) {
                iThingResultCallback.onError(businessResponse.getErrorCode(), businessResponse.getErrorMsg());
            }
        }

        @Override // com.thingclips.smart.android.network.Business.ResultListener
        /* JADX INFO: renamed from: pdqppqb, reason: merged with bridge method [inline-methods] */
        public void onSuccess(BusinessResponse businessResponse, MatterProductInfoBean matterProductInfoBean, String str) {
            IThingResultCallback iThingResultCallback = this.bdpdqbp;
            if (iThingResultCallback != null) {
                iThingResultCallback.onSuccess(matterProductInfoBean);
            }
        }
    }

    public class pbpdbqp implements Business.ResultListener<String> {
        public final /* synthetic */ IThingDataCallback bdpdqbp;

        public pbpdbqp(IThingDataCallback iThingDataCallback) {
            this.bdpdqbp = iThingDataCallback;
        }

        @Override // com.thingclips.smart.android.network.Business.ResultListener
        /* JADX INFO: renamed from: bdpdqbp, reason: merged with bridge method [inline-methods] */
        public void onFailure(BusinessResponse businessResponse, String str, String str2) {
            this.bdpdqbp.bdpdqbp(MatterErrorCode.CONNECT_DEVICE_FAILED, businessResponse.getErrorMsg());
        }

        @Override // com.thingclips.smart.android.network.Business.ResultListener
        /* JADX INFO: renamed from: pdqppqb, reason: merged with bridge method [inline-methods] */
        public void onSuccess(BusinessResponse businessResponse, String str, String str2) {
            this.bdpdqbp.pdqppqb(JSON.parseObject(str).getString("productId"));
        }
    }

    public class pbpdpdp implements Business.ResultListener<ProductResult> {
        public final /* synthetic */ IThingDataCallback bdpdqbp;

        public pbpdpdp(IThingDataCallback iThingDataCallback) {
            this.bdpdqbp = iThingDataCallback;
        }

        @Override // com.thingclips.smart.android.network.Business.ResultListener
        /* JADX INFO: renamed from: bdpdqbp, reason: merged with bridge method [inline-methods] */
        public void onFailure(BusinessResponse businessResponse, ProductResult productResult, String str) {
            this.bdpdqbp.bdpdqbp(MatterErrorCode.CONNECT_DEVICE_FAILED, businessResponse.getErrorMsg());
        }

        @Override // com.thingclips.smart.android.network.Business.ResultListener
        /* JADX INFO: renamed from: pdqppqb, reason: merged with bridge method [inline-methods] */
        public void onSuccess(BusinessResponse businessResponse, ProductResult productResult, String str) {
            if (productResult != null) {
                this.bdpdqbp.pdqppqb(productResult);
            } else {
                this.bdpdqbp.bdpdqbp(MatterErrorCode.PID_NOT_EXIST, businessResponse.getErrorMsg());
            }
        }
    }

    public class pdqppqb implements Business.ResultListener<ThirdMatterActiveBean> {
        public final /* synthetic */ IThingDataCallback bdpdqbp;

        public pdqppqb(IThingDataCallback iThingDataCallback) {
            this.bdpdqbp = iThingDataCallback;
        }

        @Override // com.thingclips.smart.android.network.Business.ResultListener
        /* JADX INFO: renamed from: bdpdqbp, reason: merged with bridge method [inline-methods] */
        public void onFailure(BusinessResponse businessResponse, ThirdMatterActiveBean thirdMatterActiveBean, String str) {
            IThingDataCallback iThingDataCallback = this.bdpdqbp;
            if (iThingDataCallback != null) {
                iThingDataCallback.bdpdqbp(MatterErrorCode.THING_DEVICE_ACTIVE_TO_CLOUD_FAILED, businessResponse.getErrorMsg());
            }
        }

        @Override // com.thingclips.smart.android.network.Business.ResultListener
        /* JADX INFO: renamed from: pdqppqb, reason: merged with bridge method [inline-methods] */
        public void onSuccess(BusinessResponse businessResponse, ThirdMatterActiveBean thirdMatterActiveBean, String str) {
            IThingDataCallback iThingDataCallback = this.bdpdqbp;
            if (iThingDataCallback != null) {
                iThingDataCallback.pdqppqb(thirdMatterActiveBean);
            }
        }
    }

    public class pppbppp implements Business.ResultListener<ArrayList<ThingMatterPairInfoBean>> {
        public final /* synthetic */ IThingDataCallback bdpdqbp;

        public pppbppp(IThingDataCallback iThingDataCallback) {
            this.bdpdqbp = iThingDataCallback;
        }

        @Override // com.thingclips.smart.android.network.Business.ResultListener
        /* JADX INFO: renamed from: bdpdqbp, reason: merged with bridge method [inline-methods] */
        public void onFailure(BusinessResponse businessResponse, ArrayList<ThingMatterPairInfoBean> arrayList, String str) {
            IThingDataCallback iThingDataCallback = this.bdpdqbp;
            if (iThingDataCallback != null) {
                iThingDataCallback.bdpdqbp(businessResponse.getErrorCode(), businessResponse.getErrorMsg());
            }
        }

        @Override // com.thingclips.smart.android.network.Business.ResultListener
        /* JADX INFO: renamed from: pdqppqb, reason: merged with bridge method [inline-methods] */
        public void onSuccess(BusinessResponse businessResponse, ArrayList<ThingMatterPairInfoBean> arrayList, String str) {
            IThingDataCallback iThingDataCallback = this.bdpdqbp;
            if (iThingDataCallback != null) {
                iThingDataCallback.pdqppqb(arrayList.get(0));
            }
        }
    }

    public class pqdbppq implements Business.ResultListener<IThingMatterMultipleFabricDevice.MultipleFabricPasscode> {
        public final /* synthetic */ IThingDataCallback bdpdqbp;

        public pqdbppq(IThingDataCallback iThingDataCallback) {
            this.bdpdqbp = iThingDataCallback;
        }

        @Override // com.thingclips.smart.android.network.Business.ResultListener
        /* JADX INFO: renamed from: bdpdqbp, reason: merged with bridge method [inline-methods] */
        public void onFailure(BusinessResponse businessResponse, IThingMatterMultipleFabricDevice.MultipleFabricPasscode multipleFabricPasscode, String str) {
            IThingDataCallback iThingDataCallback = this.bdpdqbp;
            if (iThingDataCallback != null) {
                iThingDataCallback.bdpdqbp(MatterErrorCode.FETCH_PASSCODE_FROM_CLOUD_FAILED, businessResponse.getErrorMsg());
            }
        }

        @Override // com.thingclips.smart.android.network.Business.ResultListener
        /* JADX INFO: renamed from: pdqppqb, reason: merged with bridge method [inline-methods] */
        public void onSuccess(BusinessResponse businessResponse, IThingMatterMultipleFabricDevice.MultipleFabricPasscode multipleFabricPasscode, String str) {
            IThingDataCallback iThingDataCallback = this.bdpdqbp;
            if (iThingDataCallback != null) {
                iThingDataCallback.pdqppqb(multipleFabricPasscode);
            }
        }
    }

    public class qddqppb implements Business.ResultListener<ThingMatterProductInfoBean> {
        public final /* synthetic */ IThingDataCallback bdpdqbp;

        public qddqppb(IThingDataCallback iThingDataCallback) {
            this.bdpdqbp = iThingDataCallback;
        }

        @Override // com.thingclips.smart.android.network.Business.ResultListener
        /* JADX INFO: renamed from: bdpdqbp, reason: merged with bridge method [inline-methods] */
        public void onFailure(BusinessResponse businessResponse, ThingMatterProductInfoBean thingMatterProductInfoBean, String str) {
            IThingDataCallback iThingDataCallback = this.bdpdqbp;
            if (iThingDataCallback != null) {
                iThingDataCallback.bdpdqbp(businessResponse.getErrorCode(), businessResponse.getErrorMsg());
            }
        }

        @Override // com.thingclips.smart.android.network.Business.ResultListener
        /* JADX INFO: renamed from: pdqppqb, reason: merged with bridge method [inline-methods] */
        public void onSuccess(BusinessResponse businessResponse, ThingMatterProductInfoBean thingMatterProductInfoBean, String str) {
            IThingDataCallback iThingDataCallback = this.bdpdqbp;
            if (iThingDataCallback != null) {
                iThingDataCallback.pdqppqb(thingMatterProductInfoBean);
            }
        }
    }

    public class qpppdqb implements Business.ResultListener<Boolean> {
        public final /* synthetic */ IThingDataCallback bdpdqbp;

        public qpppdqb(IThingDataCallback iThingDataCallback) {
            this.bdpdqbp = iThingDataCallback;
        }

        @Override // com.thingclips.smart.android.network.Business.ResultListener
        /* JADX INFO: renamed from: bdpdqbp, reason: merged with bridge method [inline-methods] */
        public void onFailure(BusinessResponse businessResponse, Boolean bool, String str) {
            IThingDataCallback iThingDataCallback = this.bdpdqbp;
            if (iThingDataCallback != null) {
                iThingDataCallback.bdpdqbp(businessResponse.getErrorCode(), businessResponse.getErrorMsg());
            }
        }

        @Override // com.thingclips.smart.android.network.Business.ResultListener
        /* JADX INFO: renamed from: pdqppqb, reason: merged with bridge method [inline-methods] */
        public void onSuccess(BusinessResponse businessResponse, Boolean bool, String str) {
            IThingDataCallback iThingDataCallback = this.bdpdqbp;
            if (iThingDataCallback != null) {
                iThingDataCallback.pdqppqb(bool);
            }
        }
    }

    public class qqpddqd implements Business.ResultListener<FabricInfo> {
        public final /* synthetic */ IThingDataCallback bdpdqbp;

        public qqpddqd(IThingDataCallback iThingDataCallback) {
            this.bdpdqbp = iThingDataCallback;
        }

        @Override // com.thingclips.smart.android.network.Business.ResultListener
        /* JADX INFO: renamed from: bdpdqbp, reason: merged with bridge method [inline-methods] */
        public void onFailure(BusinessResponse businessResponse, FabricInfo fabricInfo, String str) {
            IThingDataCallback iThingDataCallback = this.bdpdqbp;
            if (iThingDataCallback != null) {
                iThingDataCallback.bdpdqbp(MatterErrorCode.FETCH_FABRIC_FROM_CLOUD_FAILED, businessResponse.getErrorMsg());
            }
        }

        @Override // com.thingclips.smart.android.network.Business.ResultListener
        /* JADX INFO: renamed from: pdqppqb, reason: merged with bridge method [inline-methods] */
        public void onSuccess(BusinessResponse businessResponse, FabricInfo fabricInfo, String str) {
            IThingDataCallback iThingDataCallback = this.bdpdqbp;
            if (iThingDataCallback != null) {
                iThingDataCallback.pdqppqb(fabricInfo);
            }
        }
    }

    public class qqpdpbp implements Business.ResultListener<ArrayList<DeviceACLInfo>> {
        public final /* synthetic */ IThingDataCallback bdpdqbp;

        public qqpdpbp(IThingDataCallback iThingDataCallback) {
            this.bdpdqbp = iThingDataCallback;
        }

        @Override // com.thingclips.smart.android.network.Business.ResultListener
        /* JADX INFO: renamed from: bdpdqbp, reason: merged with bridge method [inline-methods] */
        public void onFailure(BusinessResponse businessResponse, ArrayList<DeviceACLInfo> arrayList, String str) {
            IThingDataCallback iThingDataCallback = this.bdpdqbp;
            if (iThingDataCallback != null) {
                iThingDataCallback.bdpdqbp(MatterErrorCode.ERROR_CODE_REQUEST_ACL_FAILED, businessResponse.getErrorMsg());
            }
        }

        @Override // com.thingclips.smart.android.network.Business.ResultListener
        /* JADX INFO: renamed from: pdqppqb, reason: merged with bridge method [inline-methods] */
        public void onSuccess(BusinessResponse businessResponse, ArrayList<DeviceACLInfo> arrayList, String str) {
            IThingDataCallback iThingDataCallback = this.bdpdqbp;
            if (iThingDataCallback != null) {
                iThingDataCallback.pdqppqb(arrayList);
            }
        }
    }

    public void bdpdqbp(String str, String str2, String str3, String str4, IThingResultCallback<MatterProductInfoBean> iThingResultCallback) {
        this.bdpdqbp.bppdpdq(str, str2, str3, str4, new pbddddb(iThingResultCallback));
    }

    public void bppdpdq(String str, String str2, IThingDataCallback<ThingMatterProductInfoBean> iThingDataCallback) {
        this.bdpdqbp.bppdpdq(str, str2, new qddqppb(iThingDataCallback));
    }

    public void pdqppqb(String str, String str2, IThingDataCallback<FabricInfo> iThingDataCallback) {
        this.bdpdqbp.pdqppqb(str, str2, new qqpddqd(iThingDataCallback));
    }

    public void qddqppb(String str, IThingDataCallback<ArrayList<DeviceACLInfo>> iThingDataCallback) {
        this.bdpdqbp.qddqppb(str, new qqpdpbp(iThingDataCallback));
    }

    public void bdpdqbp(String str, String str2, IThingDataCallback<ProductResult> iThingDataCallback) {
        this.bdpdqbp.bdpdqbp(str, str2, new pbpdpdp(iThingDataCallback));
    }

    public void bppdpdq(String str, IThingDataCallback<ThingMatterPairInfoBean> iThingDataCallback) {
        this.bdpdqbp.bppdpdq(str, new pppbppp(iThingDataCallback));
    }

    public void pdqppqb(String str, IThingDataCallback<ArrayList<ProductCloudFileBean>> iThingDataCallback) {
        this.bdpdqbp.pdqppqb(str, new bppdpdq(iThingDataCallback));
    }

    public void bdpdqbp(String str, IThingDataCallback<String> iThingDataCallback) {
        this.bdpdqbp.bdpdqbp(str, new pbpdbqp(iThingDataCallback));
    }

    public void pdqppqb(String str, String str2, String str3, String str4, IThingDataCallback<Boolean> iThingDataCallback) {
        this.bdpdqbp.pdqppqb(str, str2, str3, str4, new qpppdqb(iThingDataCallback));
    }

    public void bdpdqbp(String str, boolean z, IThingDataCallback<IThingMatterMultipleFabricDevice.MultipleFabricPasscode> iThingDataCallback) {
        this.bdpdqbp.bdpdqbp(str, z, new pqdbppq(iThingDataCallback));
    }

    public void bdpdqbp(long j, String str, IThingDataCallback<FabricInfo> iThingDataCallback) {
        this.bdpdqbp.bdpdqbp(j, str, new dpdbqdp(iThingDataCallback));
    }

    public void bdpdqbp(Set<String> set, IThingDataCallback<ArrayList<DeviceNodeBean>> iThingDataCallback) {
        this.bdpdqbp.bdpdqbp(set, new bpbbqdb(iThingDataCallback));
    }

    public void bdpdqbp(String str, List<Long> list, boolean z, IThingDataCallback<Boolean> iThingDataCallback) {
        this.bdpdqbp.bdpdqbp(str, list, z, new bqqppqq(iThingDataCallback));
    }

    /* JADX WARN: Code duplicated, block: B:17:0x0037  */
    public void bdpdqbp(DiscoveryResult discoveryResult, long j, IThingDataCallback<MatterNodeId> iThingDataCallback) {
        DiscoveryResult.BleDiscoveryResult bleDiscoveryResult;
        UuidInfo uuidInfo;
        String str;
        String str2;
        String str3;
        boolean z;
        String str4;
        String str5;
        String str6;
        DiscoveryResult.DiscoveryType discoveryType = discoveryResult.discoveryType;
        if (discoveryType == DiscoveryResult.DiscoveryType.MDNS) {
            UuidInfo uuidInfo2 = discoveryResult.mdnsResult.uuidInfo;
            if (uuidInfo2 == null || "66663134303631363134303631366666".equals(uuidInfo2.encryptedData)) {
                z = false;
                str4 = null;
                str5 = null;
                str6 = null;
            } else {
                str = uuidInfo2.uuid;
                str2 = uuidInfo2.counter;
                str3 = uuidInfo2.encryptedData;
                z = uuidInfo2.nodeIdReuseFlag;
                str4 = str;
                str5 = str2;
                str6 = str3;
            }
        } else if (discoveryType != DiscoveryResult.DiscoveryType.BLE || (bleDiscoveryResult = discoveryResult.bleResult) == null || (uuidInfo = bleDiscoveryResult.uuidInfo) == null) {
            z = false;
            str4 = null;
            str5 = null;
            str6 = null;
        } else {
            str = uuidInfo.uuid;
            str2 = uuidInfo.counter;
            str3 = uuidInfo.encryptedData;
            z = uuidInfo.nodeIdReuseFlag;
            str4 = str;
            str5 = str2;
            str6 = str3;
        }
        HashMap map = new HashMap();
        map.put("nodeRecovery", Boolean.valueOf(z));
        bdpdqbp(j, str4, str5, str6, JSON.toJSONString(map), iThingDataCallback);
    }

    public final void bdpdqbp(long j, String str, String str2, String str3, String str4, IThingDataCallback<MatterNodeId> iThingDataCallback) {
        com.thingclips.sdk.matter.presenter.pdqppqb.pdqppqb().initFabric(ThingSmartSdk.getApplication(), j, new bdpdqbp(j, str, str2, str3, str4, iThingDataCallback));
    }

    public void bdpdqbp(long j, int i, String str, String str2, int i2, String str3, String str4, String str5, int i3, long j2, String str6, IThingDataCallback<ThirdMatterActiveBean> iThingDataCallback) {
        this.bdpdqbp.bdpdqbp(j, i, str, str2, i2, str3, str4, str5, i3, j2, str6, new pdqppqb(iThingDataCallback));
    }

    public void bdpdqbp(String str, String str2, String str3, String str4, IThingDataCallback<ThreadBleActiveBean> iThingDataCallback) {
        this.bdpdqbp.bdpdqbp(str, str2, str3, str4, new pbbppqb(iThingDataCallback));
    }
}
