package com.thingclips.sdk.device.share;

import com.thingclips.sdk.bluetooth.pbpdbqp;
import com.thingclips.sdk.device.share.bean.AddShareInfoBean;
import com.thingclips.sdk.device.share.bean.DevShareUserBean;
import com.thingclips.sdk.device.share.bean.UserReceivedShareBean;
import com.thingclips.sdk.device.share.bean.UserReceivedShareInfoBean;
import com.thingclips.sdk.device.share.bean.UserShareInfoBean;
import com.thingclips.sdk.device.stat.StatUtils;
import com.thingclips.smart.android.base.ApiParams;
import com.thingclips.smart.android.hardware.service.GwBroadcastMonitorService;
import com.thingclips.smart.android.network.Business;
import com.thingclips.smart.home.sdk.bean.DeviceType;
import com.thingclips.smart.home.sdk.bean.PersonBean;
import com.thingclips.smart.home.sdk.bean.SharerInfoBean;
import com.thingclips.smart.interior.device.bean.DeviceRespBean;
import com.thingclips.smart.interior.device.bean.GroupRespBean;
import com.thingclips.smart.scene.model.constant.StateKey;
import com.thingclips.smart.sdk.bean.ProductBean;
import com.thingclips.smart.statsdk.bean.LinkKey;
import defpackage.qt4;
import defpackage.wy2;
import java.util.ArrayList;
import java.util.List;

/* JADX INFO: compiled from: ShareBusiness.java */
/* JADX INFO: loaded from: classes10.dex */
public class bppdpdq extends Business {
    public static final String bdpdqbp = "thing.m.sharing.device.add";
    public static final String bdqqbqd = "thing.m.sharing.mesh.remove";
    public static final String bpbbqdb = "thing.m.sharing.options.auto.share.apply";
    public static final String bppdpdq = "thing.m.sharing.sharer.remove.res";
    public static final String bpqqdpq = "thing.m.my.shared.device.list";
    public static final String bqqppqq = "thing.m.sharing.sharer.resowner.find";
    public static final String dbbpbbb = "thing.m.my.shared.device.group.list";
    public static final String dpdbqdp = "thing.m.sharing.member.name.update";
    public static final String dpdqppp = "thing.m.sharing.member.remove";
    public static final String dqdbbqp = "thing.m.sharing.device.group.account.add";
    public static final String dqdpbbd = "thing.m.sharing.sharer.detail.get";
    public static final String pbbppqb = "thing.m.sharing.device.group.remove";
    public static final String pbddddb = "thing.m.sharing.member.add";
    public static final String pbpdbqp = "thing.m.sharing.member.list";
    public static final String pbpdpdp = "thing.m.sharing.member.detail.get";
    public static final String pbpqqdp = "thing.m.sharing.device.account.add";
    public static final String pdqppqb = "thing.m.sharing.device.remove";
    public static final String ppdpppq = "thing.m.sharing.mesh.add";
    public static final String pppbppp = "thing.m.sharing.device.group.add";
    public static final String pqdbppq = "thing.m.sharing.sharer.list";
    public static final String pqpbpqd = "thing.m.sharing.sharer.remove";
    public static final String qbqqdqq = "thing.m.sharing.accept";
    public static final String qdddbpp = "thing.m.sharing.invite";
    public static final String qddqppb = "thing.m.sharing.device.member.list";
    public static final String qpbpqpq = "thing.m.device.ref.info.list";
    public static final String qpppdqb = "thing.m.sharing.device.group.member.list";
    public static final String qqdbbpp = "thing.m.sharing.device.batch.add";
    public static final String qqpddqd = "thing.m.sharing.sharer.name.update";
    public static final String qqpdpbp = "thing.m.sharing.device.list.group.list";

    public void bdpdqbp(String str, long j, Business.ResultListener<Boolean> resultListener) {
        ApiParams apiParams = new ApiParams(bdpdqbp, "1.0");
        apiParams.putPostData("relationId", Long.valueOf(j));
        apiParams.putPostData("devId", str);
        asyncRequest(apiParams, Boolean.class, resultListener);
    }

    public void bppdpdq(String str, long j, Business.ResultListener<Boolean> resultListener) {
        ApiParams apiParams = new ApiParams(pdqppqb, GwBroadcastMonitorService.mVersion);
        apiParams.putPostData("relationId", Long.valueOf(j));
        apiParams.putPostData("devId", str);
        asyncRequest(apiParams, Boolean.class, resultListener);
    }

    public void pbbppqb(long j, Business.ResultListener<Boolean> resultListener) {
        ApiParams apiParams = new ApiParams(pqpbpqd, "1.0");
        apiParams.putPostData("relationId", Long.valueOf(j));
        asyncRequest(apiParams, Boolean.class, resultListener);
    }

    public void pdqppqb(long j, long j2, Business.ResultListener<Boolean> resultListener) {
        ApiParams apiParams = new ApiParams(pbbppqb, "1.0");
        apiParams.putPostData("relationId", Long.valueOf(j2));
        apiParams.putPostData("devGroupId", Long.valueOf(j));
        asyncRequest(apiParams, Boolean.class, resultListener);
    }

    public void pppbppp(long j, Business.ResultListener<ArrayList<PersonBean>> resultListener) {
        ApiParams apiParams = new ApiParams(pbpdbqp, "1.0");
        apiParams.putPostData(StateKey.GROUP_ID, Long.valueOf(j));
        asyncArrayList(apiParams, PersonBean.class, resultListener);
    }

    public void qddqppb(long j, Business.ResultListener<ArrayList<DevShareUserBean>> resultListener) {
        ApiParams apiParams = new ApiParams(qpppdqb, "1.0");
        apiParams.putPostData("devGroupId", Long.valueOf(j));
        asyncArrayList(apiParams, DevShareUserBean.class, resultListener);
    }

    public void qpppdqb(long j, Business.ResultListener<Boolean> resultListener) {
        ApiParams apiParams = new ApiParams(dpdqppp, "1.0");
        apiParams.putPostData("relationId", Long.valueOf(j));
        asyncRequest(apiParams, Boolean.class, resultListener);
    }

    public void qddqppb(String str, long j, Business.ResultListener<Boolean> resultListener) {
        ApiParams apiParamsB = qt4.b(bdqqbqd, "1.0", "meshId", str);
        apiParamsB.putPostData("relationId", Long.valueOf(j));
        asyncRequest(apiParamsB, Boolean.class, resultListener);
    }

    public void bdpdqbp(String str, Business.ResultListener<ArrayList<DevShareUserBean>> resultListener) {
        asyncArrayList(qt4.b(qddqppb, "1.0", "devId", str), DevShareUserBean.class, resultListener);
    }

    public void bppdpdq(String str, Business.ResultListener<Boolean> resultListener) {
        ApiParams apiParamsB = qt4.b(bppdpdq, GwBroadcastMonitorService.mVersion, "resId", str);
        apiParamsB.putPostData("resType", StatUtils.pqpbpqd);
        asyncRequestBoolean(apiParamsB, resultListener);
    }

    public void pdqppqb(String str, Business.ResultListener<SharerInfoBean> resultListener) {
        asyncRequest(qt4.b(bqqppqq, "1.0", "resId", str), SharerInfoBean.class, resultListener);
    }

    public void bdpdqbp(long j, long j2, Business.ResultListener<Boolean> resultListener) {
        ApiParams apiParams = new ApiParams(pppbppp, "1.0");
        apiParams.putPostData("relationId", Long.valueOf(j2));
        apiParams.putPostData("devGroupId", Long.valueOf(j));
        asyncRequest(apiParams, Boolean.class, resultListener);
    }

    public void pdqppqb(long j, String str, Business.ResultListener<Boolean> resultListener) {
        ApiParams apiParams = new ApiParams(dpdbqdp, "1.0");
        apiParams.putPostData("relationId", Long.valueOf(j));
        apiParams.putPostData("name", str);
        asyncRequest(apiParams, Boolean.class, resultListener);
    }

    public void bppdpdq(Business.ResultListener<ArrayList<UserReceivedShareBean>> resultListener) {
        asyncArrayList(new ApiParams(pqdbppq, "2.0"), UserReceivedShareBean.class, resultListener);
    }

    public void bppdpdq(long j, Business.ResultListener<UserShareInfoBean> resultListener) {
        ApiParams apiParams = new ApiParams(pbpdpdp, "1.0");
        apiParams.putPostData("relationId", Long.valueOf(j));
        asyncRequest(apiParams, UserShareInfoBean.class, resultListener);
    }

    public void bdpdqbp(long j, String str, String str2, List<String> list, List<Long> list2, boolean z, Business.ResultListener<Long> resultListener) {
        ApiParams apiParamsB = qt4.b(pbddddb, "1.0", pbpdbqp.dqqbdqb, str);
        apiParamsB.putPostData("userAccount", str2);
        apiParamsB.putPostData("devIds", list);
        apiParamsB.putPostData("devGroupIds", list2);
        apiParamsB.setGid(j);
        apiParamsB.putPostData("autoSharing", Boolean.valueOf(z));
        asyncRequest(apiParamsB, Long.class, resultListener);
    }

    public void pdqppqb(String str, String str2, List<String> list, Business.ResultListener<Boolean> resultListener) {
        ApiParams apiParamsB = qt4.b(pbpqqdp, "1.0", pbpdbqp.dqqbdqb, str);
        apiParamsB.putPostData("userAccount", str2);
        apiParamsB.putPostData("devIds", list);
        asyncRequest(apiParamsB, Boolean.class, resultListener);
    }

    public void pdqppqb(long j, Business.ResultListener<UserShareInfoBean> resultListener) {
        ApiParams apiParams = new ApiParams(pbpdpdp, "2.0");
        apiParams.putPostData("relationId", Long.valueOf(j));
        asyncRequest(apiParams, UserShareInfoBean.class, resultListener);
    }

    public void bdpdqbp(long j, String str, String str2, List<String> list, List<Long> list2, List<String> list3, boolean z, Business.ResultListener<AddShareInfoBean> resultListener) {
        ApiParams apiParamsB = qt4.b(pbddddb, "2.0", pbpdbqp.dqqbdqb, str);
        apiParamsB.putPostData("userAccount", str2);
        apiParamsB.putPostData("devIds", list);
        apiParamsB.putPostData("meshIds", list3);
        apiParamsB.putPostData(StateKey.GROUP_ID, Long.valueOf(j));
        apiParamsB.putPostData("devGroupIds", list2);
        apiParamsB.putPostData("autoSharing", Boolean.valueOf(z));
        asyncRequest(apiParamsB, AddShareInfoBean.class, resultListener);
    }

    public void pdqppqb(String str, long j, Business.ResultListener<Boolean> resultListener) {
        ApiParams apiParamsB = qt4.b(ppdpppq, "1.0", "meshId", str);
        apiParamsB.putPostData("relationId", Long.valueOf(j));
        asyncRequest(apiParamsB, Boolean.class, resultListener);
    }

    public void pdqppqb(long j, String str, long j2, long j3, Business.ResultListener<Boolean> resultListener) {
        ApiParams apiParams = new ApiParams("thing.m.sharing.mesh.temp.add", "1.0");
        apiParams.putPostData("relationId", Long.valueOf(j));
        apiParams.putPostData("meshId", str);
        apiParams.putPostData(LinkKey.KEY_BEGIN_TIME, Long.valueOf(j2));
        apiParams.putPostData(LinkKey.KEY_END_TIME, Long.valueOf(j3));
        asyncRequest(apiParams, Boolean.class, resultListener);
    }

    public void bdpdqbp(long j, List<String> list, Business.ResultListener<Boolean> resultListener) {
        ApiParams apiParams = new ApiParams(qqdbbpp, "1.0");
        apiParams.putPostData("relationId", Long.valueOf(j));
        apiParams.putPostData("devIds", list);
        asyncRequest(apiParams, Boolean.class, resultListener);
    }

    public void pdqppqb(Business.ResultListener<ArrayList<DeviceRespBean>> resultListener) {
        asyncArrayList(wy2.a("thing.m.my.shared.device.list", "3.2", true), DeviceRespBean.class, resultListener);
    }

    public void bdpdqbp(long j, String str, Business.ResultListener<Boolean> resultListener) {
        ApiParams apiParams = new ApiParams(qqpddqd, "1.0");
        apiParams.putPostData("relationId", Long.valueOf(j));
        apiParams.putPostData("name", str);
        asyncRequest(apiParams, Boolean.class, resultListener);
    }

    public void bdpdqbp(long j, boolean z, Business.ResultListener<Boolean> resultListener) {
        ApiParams apiParams = new ApiParams(bpbbqdb, "1.0");
        apiParams.putPostData("relationId", Long.valueOf(j));
        apiParams.putPostData("optionValue", Boolean.valueOf(z));
        asyncRequest(apiParams, Boolean.class, resultListener);
    }

    public void bdpdqbp(long j, String str, String str2, long j2, Business.ResultListener<DevShareUserBean> resultListener) {
        ApiParams apiParamsB = qt4.b(dqdbbqp, "2.0", pbpdbqp.dqqbdqb, str);
        apiParamsB.putPostData("userAccount", str2);
        apiParamsB.putPostData(StateKey.GROUP_ID, Long.valueOf(j));
        apiParamsB.putPostData("devGroupId", Long.valueOf(j2));
        asyncRequest(apiParamsB, DevShareUserBean.class, resultListener);
    }

    public void bdpdqbp(Long l, String str, String str2, List<String> list, Business.ResultListener<AddShareInfoBean> resultListener) {
        ApiParams apiParamsB = qt4.b(pbpqqdp, GwBroadcastMonitorService.mVersion, pbpdbqp.dqqbdqb, str);
        apiParamsB.putPostData("userAccount", str2);
        apiParamsB.putPostData(StateKey.GROUP_ID, l);
        apiParamsB.putPostData("devIds", list);
        asyncRequest(apiParamsB, AddShareInfoBean.class, resultListener);
    }

    public void bdpdqbp(long j, Business.ResultListener<UserReceivedShareInfoBean> resultListener) {
        ApiParams apiParams = new ApiParams(dqdpbbd, "1.0");
        apiParams.putPostData("relationId", Long.valueOf(j));
        asyncRequest(apiParams, UserReceivedShareInfoBean.class, resultListener);
    }

    public void bdpdqbp(long j, String str, String str2, List<String> list, long j2, long j3, Business.ResultListener<AddShareInfoBean> resultListener) {
        ApiParams apiParamsB = qt4.b("thing.m.sharing.device.account.temp.add", "1.0", pbpdbqp.dqqbdqb, str);
        apiParamsB.putPostData("userAccount", str2);
        apiParamsB.putPostData("devIds", list);
        apiParamsB.setGid(j);
        apiParamsB.putPostData(LinkKey.KEY_BEGIN_TIME, Long.valueOf(j2));
        apiParamsB.putPostData(LinkKey.KEY_END_TIME, Long.valueOf(j3));
        asyncRequest(apiParamsB, AddShareInfoBean.class, resultListener);
    }

    public void bdpdqbp(long j, String str, long j2, long j3, Business.ResultListener<Boolean> resultListener) {
        ApiParams apiParams = new ApiParams("thing.m.sharing.device.temp.add", "1.0");
        apiParams.putPostData("relationId", Long.valueOf(j));
        apiParams.putPostData("devId", str);
        apiParams.putPostData(LinkKey.KEY_BEGIN_TIME, Long.valueOf(j2));
        apiParams.putPostData(LinkKey.KEY_END_TIME, Long.valueOf(j3));
        asyncRequest(apiParams, Boolean.class, resultListener);
    }

    public void bdpdqbp(String str, String str2, List<String> list, long j, long j2, Business.ResultListener<AddShareInfoBean> resultListener) {
        ApiParams apiParamsB = qt4.b("thing.m.sharing.mesh.account.temp.add", "1.0", pbpdbqp.dqqbdqb, str);
        apiParamsB.putPostData("userAccount", str2);
        apiParamsB.putPostData("meshIds", list);
        apiParamsB.putPostData(LinkKey.KEY_BEGIN_TIME, Long.valueOf(j));
        apiParamsB.putPostData(LinkKey.KEY_END_TIME, Long.valueOf(j2));
        asyncRequest(apiParamsB, AddShareInfoBean.class, resultListener);
    }

    public void bdpdqbp(String str, String str2, List<String> list, Business.ResultListener<AddShareInfoBean> resultListener) {
        ApiParams apiParamsB = qt4.b("thing.m.sharing.mesh.account.add", "1.0", pbpdbqp.dqqbdqb, str);
        apiParamsB.putPostData("userAccount", str2);
        apiParamsB.putPostData("meshIds", list);
        asyncRequest(apiParamsB, AddShareInfoBean.class, resultListener);
    }

    public void bdpdqbp(List<String> list, Business.ResultListener<ArrayList<ProductBean>> resultListener) {
        ApiParams apiParams = new ApiParams("thing.m.device.ref.info.list", "5.1");
        apiParams.putPostData("productIds", list);
        apiParams.setSessionRequire(true);
        apiParams.putPostData("zigbeeGroup", Boolean.TRUE);
        asyncArrayList(apiParams, ProductBean.class, resultListener);
    }

    public void bdpdqbp(Business.ResultListener<ArrayList<GroupRespBean>> resultListener) {
        asyncArrayList(wy2.a("thing.m.my.shared.device.group.list", GwBroadcastMonitorService.mVersion, true), GroupRespBean.class, resultListener);
    }

    public void bdpdqbp(String str, DeviceType deviceType, String str2, String str3, Business.ResultListener<Integer> resultListener) {
        ApiParams apiParamsB = qt4.b(qdddbpp, "1.0", "resId", str);
        apiParamsB.putPostData("resType", Integer.valueOf(deviceType.getType()));
        apiParamsB.putPostData("userAccount", str2);
        apiParamsB.putPostData(pbpdbqp.dqqbdqb, str3);
        asyncRequest(apiParamsB, Integer.class, resultListener);
    }

    public void bdpdqbp(int i, Business.ResultListener<Boolean> resultListener) {
        ApiParams apiParams = new ApiParams(qbqqdqq, "1.0");
        apiParams.putPostData("id", Integer.valueOf(i));
        asyncRequest(apiParams, Boolean.class, resultListener);
    }
}
