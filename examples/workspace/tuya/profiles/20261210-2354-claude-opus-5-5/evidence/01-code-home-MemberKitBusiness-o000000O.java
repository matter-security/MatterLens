package com.thingclips.sdk.home;

import android.text.TextUtils;
import androidx.annotation.Nullable;
import com.alibaba.fastjson.JSON;
import com.lynx.tasm.DefaultLogicExecutor;
import com.thingclips.sdk.bluetooth.pbpdbqp;
import com.thingclips.sdk.home.bean.InviteFamilyInfoBean;
import com.thingclips.sdk.home.bean.InviteListResponseBean;
import com.thingclips.sdk.home.bean.InviteMessageBean;
import com.thingclips.sdk.home.bean.MemberResponseBean;
import com.thingclips.sdk.home.bean.StorageSignResponseBean;
import com.thingclips.smart.android.base.ApiParams;
import com.thingclips.smart.android.hardware.service.GwBroadcastMonitorService;
import com.thingclips.smart.android.network.Business;
import com.thingclips.smart.android.network.ThingApiParams;
import com.thingclips.smart.home.sdk.bean.MemberWrapperBean;
import com.thingclips.smart.home.sdk.bean.RoomAuthBean;
import com.thingclips.smart.home.sdk.bean.scene.SceneAuthBean;
import com.thingclips.smart.scene.model.constant.StateKey;
import defpackage.a59;
import defpackage.bna;
import defpackage.wy2;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;

/* JADX INFO: compiled from: MemberKitBusiness.java */
/* JADX INFO: loaded from: classes10.dex */
public class o000000O extends Business {
    public static final String OooO = "m.life.group.member.get";
    public static final String OooO00o = "thing.m.group.member.add";
    public static final String OooO0O0 = "m.life.group.member.add";
    public static final String OooO0OO = "thing.m.group.member.account.add";
    public static final String OooO0Oo = "m.life.group.member.account.add";
    public static final String OooO0o = "thing.m.group.member.update";
    public static final String OooO0o0 = "thing.m.group.member.remove";
    public static final String OooO0oO = "m.life.group.member.update";
    public static final String OooO0oo = "thing.m.group.member.role.update";
    public static final String OooOO0 = "thing.m.group.member.device.list";
    public static final String OooOO0O = "thing.m.storage.upload.sign";
    public static final String OooOO0o = "thing.m.auth.room.list";
    public static final String OooOOO = "thing.m.auth.room.save";
    public static final String OooOOO0 = "thing.m.auth.rule.list";
    public static final String OooOOOO = "thing.m.auth.rule.save";
    public static final String OooOOOo = "thing.m.group.member.process";
    public static final String OooOOo = "m.life.group.invitation.code.add";
    public static final String OooOOo0 = "thing.m.group.invitation.code.add";
    public static final String OooOOoo = "thing.m.group.invitation.renew";
    public static final String OooOo = "m.life.group.invitation.member.update";
    public static final String OooOo0 = "thing.m.group.invitation.info.get";
    public static final String OooOo00 = "thing.m.group.invitation.cancel";
    public static final String OooOo0O = "m.life.group.invitation.list";
    public static final String OooOo0o = "thing.m.group.invitation.member.update";
    public static final String OooOoO = "thing.m.group.member.name.update";
    public static final String OooOoO0 = "m.life.group.owner.transfer";

    public void OooO00o(long j, String str, String str2, String str3, boolean z, Business.ResultListener<Long> resultListener) {
        ApiParams apiParams = new ApiParams(OooO00o, "2.0");
        apiParams.putPostData(StateKey.GROUP_ID, Long.valueOf(j));
        apiParams.putPostData(pbpdbqp.dqqbdqb, str);
        apiParams.putPostData("userAccount", str2);
        if (!TextUtils.isEmpty(str3)) {
            apiParams.putPostData("name", str3);
        }
        apiParams.putPostData("admin", Boolean.valueOf(z));
        asyncRequest(apiParams, Long.class, resultListener);
    }

    public void OooO0O0(long j, Business.ResultListener<Boolean> resultListener) {
        ApiParams apiParams = new ApiParams(OooO0o0, GwBroadcastMonitorService.mVersion);
        apiParams.putPostData("id", Long.valueOf(j));
        asyncRequest(apiParams, Boolean.class, resultListener);
    }

    public void OooO0OO(long j, Business.ResultListener<ArrayList<InviteListResponseBean>> resultListener) {
        ApiParams apiParams = new ApiParams(OooOo0O, "2.0");
        apiParams.putPostData(StateKey.GROUP_ID, Long.valueOf(j));
        asyncArrayList(apiParams, InviteListResponseBean.class, resultListener);
    }

    public void OooO0Oo(long j, Business.ResultListener<InviteMessageBean> resultListener) {
        ApiParams apiParamsA = wy2.a(OooOOo0, "1.0", true);
        apiParamsA.putPostData(StateKey.GROUP_ID, Long.valueOf(j));
        apiParamsA.putPostData("isMsgContent", Boolean.TRUE);
        asyncRequest(apiParamsA, InviteMessageBean.class, resultListener);
    }

    public void OooO0o(long j, Business.ResultListener<Map<String, Object>> resultListener) {
        ApiParams apiParams = new ApiParams(OooOO0, "1.0");
        apiParams.putPostData("relationId", Long.valueOf(j));
        asyncHashMap(apiParams, Object.class, resultListener);
    }

    public void OooO0o0(long j, Business.ResultListener<ArrayList<MemberResponseBean>> resultListener) {
        ApiParams apiParams = new ApiParams(OooO, GwBroadcastMonitorService.mVersion);
        apiParams.putPostData(StateKey.GROUP_ID, Long.valueOf(j));
        asyncArrayList(apiParams, MemberResponseBean.class, resultListener);
    }

    public void OooO0oO(long j, Business.ResultListener<InviteMessageBean> resultListener) {
        ApiParams apiParamsA = wy2.a(OooOOoo, "1.0", true);
        apiParamsA.putPostData("invitationId", Long.valueOf(j));
        apiParamsA.putPostData("isMsgContent", Boolean.TRUE);
        asyncRequest(apiParamsA, InviteMessageBean.class, resultListener);
    }

    public void OooO0O0(MemberWrapperBean memberWrapperBean, Business.ResultListener<Boolean> resultListener) {
        ApiParams apiParams = new ApiParams(OooO0oO, "4.0");
        apiParams.putPostData("memberId", Long.valueOf(memberWrapperBean.getMemberId()));
        if (memberWrapperBean.getRole() != -999) {
            apiParams.putPostData("role", Integer.valueOf(memberWrapperBean.getRole()));
        }
        if (!TextUtils.isEmpty(memberWrapperBean.getNickName())) {
            apiParams.putPostData("name", memberWrapperBean.getNickName());
        }
        if (!TextUtils.isEmpty(memberWrapperBean.getHeadPic())) {
            apiParams.putPostData("headPic", memberWrapperBean.getHeadPic());
        }
        if (memberWrapperBean.getCustomRoleId() != null) {
            apiParams.putPostData("customRoleId", memberWrapperBean.getCustomRoleId());
        }
        asyncRequest(apiParams, Boolean.class, resultListener);
    }

    public void OooO0OO(long j, long j2, Business.ResultListener<Boolean> resultListener) {
        ApiParams apiParams = new ApiParams(OooOoO0, "1.0");
        apiParams.putPostData(ThingApiParams.KEY_GID, Long.valueOf(j));
        apiParams.putPostData("memberId", Long.valueOf(j2));
        asyncRequest(apiParams, Boolean.class, resultListener);
    }

    public void OooO00o(MemberWrapperBean memberWrapperBean, Business.ResultListener<Long> resultListener) {
        ApiParams apiParams = new ApiParams(OooO0O0, "7.0");
        apiParams.putPostData(StateKey.GROUP_ID, Long.valueOf(memberWrapperBean.getHomeId()));
        apiParams.putPostData("name", memberWrapperBean.getNickName());
        if (memberWrapperBean.getRole() != -999) {
            apiParams.putPostData("role", Integer.valueOf(memberWrapperBean.getRole()));
        }
        if (!TextUtils.isEmpty(memberWrapperBean.getHeadPic())) {
            apiParams.putPostData("headPic", memberWrapperBean.getHeadPic());
        }
        if (!TextUtils.isEmpty(memberWrapperBean.getAccount()) && !TextUtils.isEmpty(memberWrapperBean.getCountryCode())) {
            apiParams.putPostData(pbpdbqp.dqqbdqb, memberWrapperBean.getCountryCode());
            apiParams.putPostData("userAccount", memberWrapperBean.getAccount());
        }
        apiParams.putPostData("autoAccept", Boolean.valueOf(memberWrapperBean.isAutoAccept()));
        if (memberWrapperBean.getCustomRoleId() != null) {
            apiParams.putPostData("customRoleId", memberWrapperBean.getCustomRoleId());
        }
        asyncRequest(apiParams, Long.class, resultListener);
    }

    public void OooO0O0(long j, boolean z, Business.ResultListener<Boolean> resultListener) {
        ApiParams apiParams = new ApiParams(OooO0oo, "1.0");
        apiParams.putPostData("id", Long.valueOf(j));
        apiParams.putPostData("admin", Boolean.valueOf(z));
        asyncRequest(apiParams, Boolean.class, resultListener);
    }

    public void OooO0O0(long j, long j2, Business.ResultListener<ArrayList<SceneAuthBean>> resultListener) {
        ApiParams apiParams = new ApiParams(OooOOO0, "1.0");
        apiParams.putPostData("ownerId", Long.valueOf(j));
        apiParams.putPostData("memberId", Long.valueOf(j2));
        asyncArrayList(apiParams, SceneAuthBean.class, resultListener);
    }

    public void OooO00o(long j, String str, boolean z, Business.ResultListener<Boolean> resultListener) {
        ApiParams apiParams = new ApiParams(OooO0o, "2.0");
        apiParams.putPostData("id", Long.valueOf(j));
        apiParams.putPostData("name", str);
        apiParams.putPostData("admin", Boolean.valueOf(z));
        asyncRequest(apiParams, Boolean.class, resultListener);
    }

    public void OooO0O0(long j, long j2, List<String> list, Business.ResultListener<Boolean> resultListener) {
        ApiParams apiParams = new ApiParams(OooOOOO, "1.0");
        apiParams.putPostData("ownerId", Long.valueOf(j));
        apiParams.putPostData("memberId", Long.valueOf(j2));
        apiParams.putPostData("ruleIds", JSON.toJSONString(list));
        asyncRequest(apiParams, Boolean.class, resultListener);
    }

    public void OooO00o(long j, String str, Business.ResultListener<Boolean> resultListener) {
        ApiParams apiParams = new ApiParams(OooOoO, "1.0");
        apiParams.putPostData("id", Long.valueOf(j));
        apiParams.putPostData("name", str);
        asyncRequest(apiParams, Boolean.class, resultListener);
    }

    public void OooO0O0(String str, Business.ResultListener<StorageSignResponseBean> resultListener) {
        ApiParams apiParamsA = a59.a(OooOOOo, "1.0", "uploadFileName", str, true);
        apiParamsA.putPostData("type", "image");
        apiParamsA.putPostData(DefaultLogicExecutor.EVENT_METHOD, "PUT");
        apiParamsA.putPostData("biz", "memberavatar");
        asyncRequest(apiParamsA, StorageSignResponseBean.class, resultListener);
    }

    public void OooO00o(long j, long j2, Business.ResultListener<ArrayList<RoomAuthBean>> resultListener) {
        ApiParams apiParams = new ApiParams(OooOO0o, "1.0");
        apiParams.putPostData("ownerId", Long.valueOf(j));
        apiParams.putPostData("memberId", Long.valueOf(j2));
        asyncArrayList(apiParams, RoomAuthBean.class, resultListener);
    }

    public void OooO00o(long j, long j2, List<Long> list, Business.ResultListener<Boolean> resultListener) {
        ApiParams apiParams = new ApiParams(OooOOO, "1.0");
        apiParams.putPostData("rooms", JSON.toJSONString(list));
        apiParams.putPostData("ownerId", Long.valueOf(j));
        apiParams.putPostData("memberId", Long.valueOf(j2));
        asyncRequest(apiParams, Boolean.class, resultListener);
    }

    public void OooO00o(long j, String str, String str2, boolean z, Business.ResultListener<Boolean> resultListener) {
        ApiParams apiParams = new ApiParams(OooO0OO, "1.0");
        apiParams.putPostData("id", Long.valueOf(j));
        apiParams.putPostData(pbpdbqp.dqqbdqb, str);
        apiParams.putPostData("userAccount", str2);
        apiParams.putPostData("admin", Boolean.valueOf(z));
        asyncRequest(apiParams, Boolean.class, resultListener);
    }

    public void OooO00o(long j, String str, String str2, int i, Business.ResultListener<Boolean> resultListener) {
        ApiParams apiParams = new ApiParams(OooO0OO, "1.1");
        apiParams.putPostData("id", Long.valueOf(j));
        apiParams.putPostData(pbpdbqp.dqqbdqb, str);
        bna.a(i, apiParams, "userAccount", str2, "role");
        asyncRequest(apiParams, Boolean.class, resultListener);
    }

    public void OooO00o(long j, String str, String str2, int i, Long l, Business.ResultListener<Boolean> resultListener) {
        ApiParams apiParams = new ApiParams(OooO0Oo, "2.0");
        apiParams.putPostData("memberId", Long.valueOf(j));
        apiParams.putPostData(pbpdbqp.dqqbdqb, str);
        bna.a(i, apiParams, "userAccount", str2, "role");
        if (l != null) {
            apiParams.putPostData("customRoleId", l);
        }
        asyncRequest(apiParams, Boolean.class, resultListener);
    }

    public void OooO00o(long j, boolean z, Business.ResultListener<Boolean> resultListener) {
        ApiParams apiParamsA = wy2.a(OooOOOo, "1.0", true);
        apiParamsA.putPostData(ThingApiParams.KEY_GID, Long.valueOf(j));
        apiParamsA.putPostData("action", Boolean.valueOf(z));
        asyncRequest(apiParamsA, Boolean.class, resultListener);
    }

    public void OooO00o(long j, int i, @Nullable Long l, Business.ResultListener<InviteMessageBean> resultListener) {
        ApiParams apiParamsA = wy2.a(OooOOo, "2.0", true);
        apiParamsA.putPostData(StateKey.GROUP_ID, Long.valueOf(j));
        apiParamsA.putPostData("isMsgContent", Boolean.TRUE);
        apiParamsA.putPostData("role", Integer.valueOf(i));
        if (l != null) {
            apiParamsA.putPostData("customRoleId", l);
        }
        asyncRequest(apiParamsA, InviteMessageBean.class, resultListener);
    }

    public void OooO00o(String str, Business.ResultListener<InviteFamilyInfoBean> resultListener) {
        asyncRequest(a59.a(OooOo0, "1.0", "invitationCode", str, true), InviteFamilyInfoBean.class, resultListener);
    }

    public void OooO00o(long j, Business.ResultListener<Boolean> resultListener) {
        ApiParams apiParamsA = wy2.a(OooOo00, "1.0", true);
        apiParamsA.putPostData("invitationId", Long.valueOf(j));
        asyncRequest(apiParamsA, Boolean.class, resultListener);
    }

    public void OooO00o(long j, String str, int i, Business.ResultListener<Boolean> resultListener) {
        ApiParams apiParamsA = wy2.a(OooOo0o, "1.0", true);
        apiParamsA.putPostData("invitationId", Long.valueOf(j));
        bna.a(i, apiParamsA, "name", str, "role");
        asyncRequest(apiParamsA, Boolean.class, resultListener);
    }

    public void OooO00o(long j, String str, int i, @Nullable Long l, Business.ResultListener<Boolean> resultListener) {
        ApiParams apiParamsA = wy2.a(OooOo, "2.0", true);
        apiParamsA.putPostData("invitationId", Long.valueOf(j));
        bna.a(i, apiParamsA, "name", str, "role");
        if (l != null) {
            apiParamsA.putPostData("customRoleId", l);
        }
        asyncRequest(apiParamsA, Boolean.class, resultListener);
    }
}
