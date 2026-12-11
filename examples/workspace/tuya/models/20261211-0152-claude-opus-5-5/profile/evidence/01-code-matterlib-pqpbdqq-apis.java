package com.thingclips.sdk.matterlib;

import android.text.TextUtils;
import chip.platform.ConfigurationManager;
import com.alibaba.fastjson.JSONObject;
import com.thingclips.sdk.blelib.channel.packet.Packet;
import com.thingclips.sdk.matter.bean.FabricInfo;
import com.thingclips.sdk.matter.model.bean.DeviceACLInfo;
import com.thingclips.sdk.matter.model.bean.MatterNodeId;
import com.thingclips.sdk.matter.model.bean.ProductResult;
import com.thingclips.sdk.matter.model.bean.VendorInfo;
import com.thingclips.smart.android.base.ApiParams;
import com.thingclips.smart.android.common.utils.ThingCommonUtil;
import com.thingclips.smart.android.hardware.service.GwBroadcastMonitorService;
import com.thingclips.smart.android.network.Business;
import com.thingclips.smart.android.network.ThingApiParams;
import com.thingclips.smart.android.network.business.BusinessResult;
import com.thingclips.smart.scene.model.constant.StateKey;
import com.thingclips.smart.sdk.ThingBaseSdk;
import com.thingclips.smart.sdk.api.IThingMatterMultipleFabricDevice;
import com.thingclips.smart.sdk.bean.DeviceNodeBean;
import com.thingclips.smart.sdk.bean.MatterProductInfoBean;
import com.thingclips.smart.sdk.bean.ProductCloudFileBean;
import com.thingclips.smart.sdk.bean.ThingMatterPairInfoBean;
import com.thingclips.smart.sdk.bean.ThingMatterProductInfoBean;
import com.thingclips.smart.sdk.bean.ThirdMatterActiveBean;
import com.thingclips.smart.sdk.bean.ThreadBleActiveBean;
import defpackage.a59;
import defpackage.bna;
import defpackage.mv9;
import defpackage.rg9;
import defpackage.wy2;
import java.util.ArrayList;
import java.util.List;
import java.util.Set;

/* JADX INFO: loaded from: classes10.dex */
public class pqpbdqq extends Business {
    public static final String bdpdqbp = "smartlife.m.matter.node.alloc";
    public static final String bpbbqdb = "m.thing.matter.dp.convert.config.batch.get";
    public static final String bppdpdq = "smartlife.m.matter.derivation.passcode.get";
    public static final String bqqppqq = "m.thing.matter.device.attestation.pki.check";
    public static final String dpdbqdp = "m.thing.matter.multi.fabric.check";
    public static final String dpdqppp = "m.thing.matter.ble.active";
    public static final String dqdbbqp = "m.thing.matter.third.product.create.result";
    public static final String dqdpbbd = "smartlife.m.matter.noc.issue";
    public static final String pbbppqb = "m.thing.device.matter.acl.sync";
    public static final String pbddddb = "smartlife.m.device.meta.save";
    public static final String pbpdbqp = "m.thing.matter.third.product.info.get";
    public static final String pbpdpdp = "m.thing.matter.product.info.get";
    public static final String pbpqqdp = "m.thing.matter.vendor.info.get";
    public static final String pdqppqb = "m.thing.matter.third.device.active";
    public static final String pppbppp = "m.thing.matter.noc.issue";
    public static final String pqdbppq = "smartlife.m.matter.code.batch.get";
    public static final String pqpbpqd = "m.thing.matter.thread.status.bind";
    public static final String qddqppb = "smartlife.m.matter.device.node.batch.get";
    public static final String qpppdqb = "smartlife.m.device.matter.acl.report";
    public static final String qqpddqd = "s.m.gw.location.update";
    public static final String qqpdpbp = "m.thing.matter.paa.cert.get";

    public void bdpdqbp(String str, Business.ResultListener<String> resultListener) {
        ApiParams apiParamsA = a59.a(dpdbqdp, "1.0", "uuid", str, true);
        apiParamsA.putPostData(com.thingclips.sdk.hardware.qbpppdb.pppbppp.dpdbqdp, "");
        asyncRequest(apiParamsA, String.class, resultListener);
    }

    public void bppdpdq(String str, String str2, Business.ResultListener<ThingMatterProductInfoBean> resultListener) {
        ApiParams apiParamsA = a59.a(pbpdpdp, "1.0", dddbppd.pppbppp, str, true);
        apiParamsA.putPostData("pid", str2);
        asyncRequest(apiParamsA, ThingMatterProductInfoBean.class, resultListener);
    }

    public void pdqppqb(String str, String str2, Business.ResultListener<FabricInfo> resultListener) {
        ApiParams apiParamsA = a59.a(dqdpbbd, "1.0", "devId", str, true);
        apiParamsA.putPostData("pubKey", str2);
        asyncRequest(apiParamsA, FabricInfo.class, resultListener);
    }

    public void qddqppb(String str, Business.ResultListener<ArrayList<DeviceACLInfo>> resultListener) {
        asyncArrayList(a59.a(pbbppqb, "1.0", "devId", str, true), DeviceACLInfo.class, resultListener);
    }

    public void qddqppb(String str, String str2, Business.ResultListener<Boolean> resultListener) {
        ApiParams apiParamsA = a59.a(pbddddb, "1.0", "devId", str, true);
        apiParamsA.putPostData("metas", str2);
        asyncRequest(apiParamsA, Boolean.class, resultListener);
    }

    public void bdpdqbp(String str, String str2, Business.ResultListener<ProductResult> resultListener) {
        ApiParams apiParamsA = a59.a(dqdbbqp, "2.0", "productId", str, true);
        apiParamsA.putPostData(com.thingclips.sdk.hardware.qbpppdb.pppbppp.dpdbqdp, str2);
        asyncRequest(apiParamsA, ProductResult.class, resultListener);
    }

    public void bppdpdq(String str, String str2, String str3, String str4, Business.ResultListener<MatterProductInfoBean> resultListener) {
        ApiParams apiParamsA = a59.a(pbpdbqp, GwBroadcastMonitorService.mVersion, dddbppd.pppbppp, str, true);
        apiParamsA.putPostData("pid", str2);
        apiParamsA.putPostData("moduleKey", str3);
        apiParamsA.putPostData(com.thingclips.sdk.hardware.qbpppdb.pppbppp.dpdbqdp, str4);
        asyncRequest(apiParamsA, MatterProductInfoBean.class, resultListener);
    }

    public void pdqppqb(String str, Business.ResultListener<ArrayList<ProductCloudFileBean>> resultListener) {
        asyncArrayList(a59.a(bpbbqdb, "1.0", "productInfos", str, true), ProductCloudFileBean.class, resultListener);
    }

    public void pdqppqb(String str, String str2, String str3, String str4, Business.ResultListener<Boolean> resultListener) {
        ApiParams apiParamsA = a59.a(pqpbpqd, "1.0", "devId", str, true);
        apiParamsA.putPostData("nodeId", str2);
        apiParamsA.putPostData("matterNodeId", str3);
        apiParamsA.putPostData("parentId", str4);
        apiParamsA.putPostData("sv", "1.0");
        apiParamsA.putPostData(com.thingclips.sdk.hardware.qbpppdb.pppbppp.dpdbqdp, "");
        asyncRequest(apiParamsA, Boolean.class, resultListener);
    }

    public void bdpdqbp(List<Integer> list, Business.ResultListener<ArrayList<VendorInfo>> resultListener) {
        ApiParams apiParams = new ApiParams(pbpqqdp, "1.0");
        apiParams.setSessionRequire(true);
        apiParams.putPostData("vendorIds", list);
        asyncArrayList(apiParams, VendorInfo.class, resultListener);
    }

    public void bppdpdq(String str, Business.ResultListener<ArrayList<ThingMatterPairInfoBean>> resultListener) {
        asyncArrayList(a59.a(pqdbppq, "1.0", "codes", str, true), ThingMatterPairInfoBean.class, resultListener);
    }

    public void bdpdqbp(long j, String str, Business.ResultListener<FabricInfo> resultListener) {
        bdpdqbp(j, 0L, 2, str, true, resultListener);
    }

    public void bdpdqbp(long j, long j2, int i, String str, boolean z, Business.ResultListener<FabricInfo> resultListener) {
        ApiParams apiParamsA = rg9.a(pppbppp, "1.0", j, true);
        apiParamsA.putPostData(ThingApiParams.KEY_GID, String.valueOf(j));
        bna.a(i, apiParamsA, "pubKey", str, "type");
        if (i != 1) {
            apiParamsA.putPostData(com.thingclips.sdk.hardware.qbpppdb.pppbppp.dpdbqdp, "");
        } else {
            apiParamsA.putPostData(com.thingclips.sdk.hardware.qbpppdb.pppbppp.dpdbqdp, "{\"matterNodeId\":" + j2 + ", \"needCat\":" + z + "}");
        }
        asyncRequest(apiParamsA, FabricInfo.class, resultListener);
    }

    public void bdpdqbp(long j, String str, String str2, String str3, int i, String str4, String str5, Business.ResultListener<MatterNodeId> resultListener) {
        ApiParams apiParamsA = wy2.a(bdpdqbp, "1.0", true);
        if (j != 0) {
            apiParamsA.setGid(j);
        }
        apiParamsA.putPostData("uuid", str);
        apiParamsA.putPostData("counter", str2);
        bna.a(i, apiParamsA, "encryptedStr", str3, "type");
        apiParamsA.putPostData("elementId", str4);
        apiParamsA.putPostData(com.thingclips.sdk.hardware.qbpppdb.pppbppp.dpdbqdp, str5);
        asyncRequest(apiParamsA, MatterNodeId.class, resultListener);
    }

    public void bdpdqbp(long j, int i, String str, String str2, int i2, String str3, String str4, String str5, int i3, long j2, String str6, Business.ResultListener<ThirdMatterActiveBean> resultListener) {
        ApiParams apiParamsA = rg9.a(pdqppqb, "1.0", j, true);
        apiParamsA.putPostData(ThingApiParams.KEY_GID, Long.valueOf(j));
        apiParamsA.putPostData(ThingApiParams.KEY_TIME_ZONE_ID, ThingCommonUtil.getTimeZoneId());
        apiParamsA.putPostData("productId", str3);
        if (!TextUtils.isEmpty(str)) {
            apiParamsA.putPostData("name", str);
        } else {
            apiParamsA.putPostData("name", "");
        }
        if (!TextUtils.isEmpty(str2)) {
            apiParamsA.putPostData("softVersion", str2);
        } else {
            apiParamsA.putPostData("softVersion", "");
        }
        mv9.c(i2, apiParamsA, StateKey.SOURCE, "vendorId", str4);
        mv9.c(i, apiParamsA, "protocolType", "matterPid", str5);
        apiParamsA.putPostData(ConfigurationManager.kConfigKey_SetupDiscriminator, Integer.valueOf(i3));
        apiParamsA.putPostData("nodeId", Long.valueOf(j2));
        apiParamsA.putPostData(com.thingclips.sdk.hardware.qbpppdb.pppbppp.dpdbqdp, str6);
        asyncRequest(apiParamsA, ThirdMatterActiveBean.class, resultListener);
    }

    public void bdpdqbp(String str, boolean z, Business.ResultListener<IThingMatterMultipleFabricDevice.MultipleFabricPasscode> resultListener) {
        ApiParams apiParamsA = a59.a(bppdpdq, "1.0", "devId", str, true);
        apiParamsA.putPostData("forceRefresh", Boolean.valueOf(z));
        asyncRequest(apiParamsA, IThingMatterMultipleFabricDevice.MultipleFabricPasscode.class, resultListener);
    }

    public void bdpdqbp(Set<String> set, Business.ResultListener<ArrayList<DeviceNodeBean>> resultListener) {
        ApiParams apiParams = new ApiParams(qddqppb, "1.0");
        apiParams.setSessionRequire(true);
        apiParams.putPostData("devIds", set);
        asyncArrayList(apiParams, DeviceNodeBean.class, resultListener);
    }

    public void bdpdqbp(String str, List<Long> list, boolean z, Business.ResultListener<Boolean> resultListener) {
        ApiParams apiParamsA = a59.a(qpppdqb, "1.0", "devId", str, true);
        apiParamsA.putPostData("subjects", list);
        apiParamsA.putPostData(Packet.ACK, Integer.valueOf(z ? 1 : 0));
        asyncRequest(apiParamsA, Boolean.class, resultListener);
    }

    public void bdpdqbp(String str) {
        ApiParams apiParamsA = a59.a("s.m.gw.location.update", "2.0", com.thingclips.sdk.mqtt.pdqppqb.bppdpdq, str, true);
        apiParamsA.putPostData(ThingApiParams.KEY_LAT, ThingBaseSdk.getLatitude());
        apiParamsA.putPostData(ThingApiParams.KEY_LON, ThingBaseSdk.getLongitude());
        asyncRequest(apiParamsA);
    }

    public BusinessResult<String> bdpdqbp(String str, String str2) {
        ApiParams apiParamsA = a59.a(qqpdpbp, "1.0", "subjectKeyId", str, true);
        apiParamsA.putPostData(com.thingclips.sdk.hardware.qbpppdb.pppbppp.dpdbqdp, str2);
        return syncRequest(apiParamsA, String.class);
    }

    public BusinessResult<String> bdpdqbp(String str, String str2, String str3, String str4, String str5, String str6) {
        ApiParams apiParamsA = a59.a(bqqppqq, "1.0", "paiAuthorityKeyIdentifier", str, true);
        apiParamsA.putPostData("paiIssuer", str2);
        apiParamsA.putPostData("paiSerialNumber", str3);
        apiParamsA.putPostData("dacAuthorityKeyIdentifier", str4);
        apiParamsA.putPostData("dacIssuer", str5);
        apiParamsA.putPostData("dacSerialNumber", str6);
        return syncRequest(apiParamsA, String.class);
    }

    public void bdpdqbp(String str, String str2, String str3, String str4, Business.ResultListener<ThreadBleActiveBean> resultListener) {
        ApiParams apiParamsA = a59.a(dpdqppp, "1.0", "uuid", str, true);
        apiParamsA.putPostData("productId", str2);
        apiParamsA.putPostData("sv", str4);
        apiParamsA.putPostData(com.thingclips.sdk.mqtt.pdqppqb.pppbppp, "1.0");
        apiParamsA.putPostData("cloudPv", "2.2");
        apiParamsA.putPostData(com.thingclips.sdk.hardware.qbpppdb.pbpdbqp.qqpdpbp, ThingCommonUtil.getTimeZoneByZZ());
        apiParamsA.putPostData(ThingApiParams.KEY_GID, str3);
        JSONObject jSONObject = new JSONObject();
        jSONObject.put("threadWithBLE", (Object) Boolean.TRUE);
        apiParamsA.putPostData(com.thingclips.sdk.hardware.qbpppdb.pppbppp.dpdbqdp, jSONObject.toJSONString());
        asyncRequest(apiParamsA, ThreadBleActiveBean.class, resultListener);
    }
}
