package defpackage;

import com.thingclips.smart.android.base.ApiParams;
import com.thingclips.smart.device.list.api.bean.AclSyncStatus;
import com.thingclips.smart.device.list.data.manager.a;
import com.thingclips.smart.sdk.api.IThingDataCallback;
import com.thingclips.smart.sdk.bean.DeviceNodeBean;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.Set;
import kotlin.Pair;
import kotlin.jvm.internal.Intrinsics;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

/* JADX INFO: compiled from: MatterDeviceRepository.kt */
/* JADX INFO: loaded from: classes12.dex */
public final class zns implements IThingDataCallback<ArrayList<DeviceNodeBean>> {

    /* JADX INFO: renamed from: a, reason: collision with root package name */
    @NotNull
    public final g5q f51755a;
    public final long b;

    @NotNull
    public final Set<String> c;
    public final long d;

    @NotNull
    public final ArrayList e;

    public zns(long j, long j2, @NotNull g5q repository, @NotNull ArrayList tpMatter, @NotNull Set reqDevIds) {
        Intrinsics.checkNotNullParameter(repository, "repository");
        Intrinsics.checkNotNullParameter(reqDevIds, "reqDevIds");
        Intrinsics.checkNotNullParameter(tpMatter, "tpMatter");
        this.f51755a = repository;
        this.b = j;
        this.c = reqDevIds;
        this.d = j2;
        this.e = tpMatter;
    }

    @Override // com.thingclips.smart.sdk.api.IThingDataCallback
    /* JADX INFO: renamed from: onError */
    public final void bdpdqbp(@Nullable final String str, @Nullable final String str2) {
        em2.g(new Runnable(str, str2) { // from class: xns
            public final /* synthetic */ String b;

            {
                this.b = str2;
            }

            @Override // java.lang.Runnable
            public final void run() {
                zns znsVar = this.f48984a;
                g5q g5qVar = znsVar.f51755a;
                g5qVar.getClass();
                StringBuilder sb = new StringBuilder("MatterDeviceRepository => get node info error: reqSeq=");
                long j = znsVar.b;
                sb.append(j);
                sb.append(", currentSeq=");
                sb.append(g5qVar.i);
                sb.append(", error=");
                sb.append(this.b);
                xc4.d(sb.toString());
                if (j != g5qVar.i) {
                    StringBuilder sbA = u29.a(j, "MatterDeviceRepository => drop stale fetchNodes error callback: reqSeq=", ", currentSeq=");
                    sbA.append(g5qVar.i);
                    xc4.d(sbA.toString());
                } else {
                    g5qVar.j = null;
                    g5qVar.k = null;
                    g5qVar.n = 0L;
                }
            }
        });
    }

    @Override // com.thingclips.smart.sdk.api.IThingDataCallback
    /* JADX INFO: renamed from: onSuccess */
    public final void pdqppqb(ArrayList<DeviceNodeBean> arrayList) {
        final ArrayList<DeviceNodeBean> result = arrayList;
        Intrinsics.checkNotNullParameter(result, "result");
        em2.g(new Runnable() { // from class: yns
            @Override // java.lang.Runnable
            public final void run() {
                zns znsVar = this.f50375a;
                g5q g5qVar = znsVar.f51755a;
                Set<String> reqDevIds = znsVar.c;
                Intrinsics.checkNotNullParameter(reqDevIds, "reqDevIds");
                ArrayList<DeviceNodeBean> result2 = result;
                Intrinsics.checkNotNullParameter(result2, "result");
                ArrayList list = znsVar.e;
                Intrinsics.checkNotNullParameter(list, "tpMatter");
                StringBuilder sb = new StringBuilder("MatterDeviceRepository => get node info: reqSeq=");
                long j = znsVar.b;
                sb.append(j);
                sb.append(", currentSeq=");
                sb.append(g5qVar.i);
                sb.append(", count=");
                sb.append(result2.size());
                xc4.c(sb.toString());
                if (j != g5qVar.i) {
                    StringBuilder sbA = u29.a(j, "MatterDeviceRepository => drop stale fetchNodes callback: reqSeq=", ", currentSeq=");
                    sbA.append(g5qVar.i);
                    xc4.c(sbA.toString());
                    return;
                }
                g5qVar.j = null;
                g5qVar.k = null;
                if (result2.isEmpty()) {
                    return;
                }
                g5qVar.n = ((Number) g5qVar.o.invoke()).longValue();
                g5qVar.l = reqDevIds;
                g5qVar.m = Long.valueOf(znsVar.d);
                HashMap map = (HashMap) g5qVar.h.getValue();
                LinkedHashMap linkedHashMap = new LinkedHashMap(yz9.a(16, result2));
                for (DeviceNodeBean deviceNodeBean : result2) {
                    Pair pair = new Pair(deviceNodeBean.devId, Boolean.valueOf(deviceNodeBean.control));
                    linkedHashMap.put(pair.getFirst(), pair.getSecond());
                }
                map.putAll(linkedHashMap);
                a callback = g5qVar.a();
                if (callback != null) {
                    Intrinsics.checkNotNullParameter(list, "list");
                    if (list.isEmpty()) {
                        xc4.d("AclWriter => list is empty, skip getAclStatus");
                        return;
                    }
                    ArrayList ids = new ArrayList();
                    for (Object obj : list) {
                        AclSyncStatus aclSyncStatus = (AclSyncStatus) ((HashMap) callback.e.getValue()).get((String) obj);
                        if (aclSyncStatus == null || !aclSyncStatus.aclSyncComplete() || aclSyncStatus.isOverLimit()) {
                            ids.add(obj);
                        }
                    }
                    if (ids.isEmpty()) {
                        xc4.d("AclWriter => all devices in list already synced, skip getAclStatus");
                        return;
                    }
                    xc4.d("AclWriter => start getAclStatus for needQueryList: " + ids + " (total: " + list.size() + ')');
                    b4q b4qVar = (b4q) callback.c.getValue();
                    b4qVar.getClass();
                    Intrinsics.checkNotNullParameter(ids, "ids");
                    Intrinsics.checkNotNullParameter(callback, "callback");
                    ApiParams apiParams = new ApiParams("thing.m.matter.device.acl.sync.list", "1.0");
                    apiParams.putPostData("deviceIds", ids);
                    b4qVar.asyncArrayList(apiParams, AclSyncStatus.class, callback);
                }
            }
        });
    }
}
