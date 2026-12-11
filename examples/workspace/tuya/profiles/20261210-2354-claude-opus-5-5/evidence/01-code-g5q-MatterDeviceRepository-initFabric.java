package defpackage;

import com.thingclips.smart.device.list.api.bean.AclSyncStatus;
import com.thingclips.smart.device.list.api.bean.DeviceCardHint;
import com.thingclips.smart.device.list.api.bean.DeviceListConfig;
import com.thingclips.smart.device.list.api.bean.MatterHint;
import com.thingclips.smart.device.list.api.bean.ui.HomeItemUIBean;
import com.thingclips.smart.device.list.api.data.minor.ISingleMinorDataRepository;
import com.thingclips.smart.sdk.api.IThingMatterDevicePlugin;
import com.thingclips.smart.sdk.bean.DeviceBean;
import com.thingclips.smart.sdk.bean.OpenFabricInfo;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.Iterator;
import java.util.Set;
import java.util.concurrent.ConcurrentHashMap;
import kotlin.Lazy;
import kotlin.LazyKt;
import kotlin.collections.CollectionsKt;
import kotlin.jvm.internal.Intrinsics;
import kotlin.jvm.internal.SourceDebugExtension;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

/* JADX INFO: compiled from: MatterDeviceRepository.kt */
/* JADX INFO: loaded from: classes12.dex */
@SourceDebugExtension({"SMAP\nMatterDeviceRepository.kt\nKotlin\n*S Kotlin\n*F\n+ 1 MatterDeviceRepository.kt\ncom/thingclips/smart/device/list/data/manager/MatterDeviceRepository\n+ 2 _Collections.kt\nkotlin/collections/CollectionsKt___CollectionsKt\n*L\n1#1,312:1\n1863#2,2:313\n1187#2,2:315\n1261#2,4:317\n774#2:321\n865#2,2:322\n1557#2:324\n1628#2,3:325\n774#2:328\n865#2,2:329\n1557#2:331\n1628#2,3:332\n*S KotlinDebug\n*F\n+ 1 MatterDeviceRepository.kt\ncom/thingclips/smart/device/list/data/manager/MatterDeviceRepository\n*L\n85#1:313,2\n195#1:315,2\n195#1:317,4\n219#1:321\n219#1:322,2\n228#1:324\n228#1:325,3\n247#1:328\n247#1:329,2\n247#1:331\n247#1:332,3\n*E\n"})
public final class g5q implements ISingleMinorDataRepository {

    @Nullable
    public com.thingclips.smart.device.list.data.manager.a d;
    public long i;

    @Nullable
    public Set<String> j;

    @Nullable
    public Long k;

    @Nullable
    public Set<String> l;

    @Nullable
    public Long m;
    public long n;

    /* JADX INFO: renamed from: a, reason: collision with root package name */
    @NotNull
    public final Lazy f23769a = LazyKt.lazy(new y4q());

    @NotNull
    public final Lazy b = LazyKt.lazy(new z4q());

    @NotNull
    public final a5q c = new a5q(this, 0);

    @NotNull
    public final Lazy e = LazyKt.lazy(new smk(1));

    @NotNull
    public final Lazy f = LazyKt.lazy(new b5q());

    @NotNull
    public final Lazy g = LazyKt.lazy(new tgn(1));

    @NotNull
    public final Lazy h = LazyKt.lazy(new c5q());

    @NotNull
    public final d5q o = new d5q(0);

    /* JADX INFO: compiled from: MatterDeviceRepository.kt */
    public static final class a extends nq00<OpenFabricInfo> {

        /* JADX INFO: renamed from: a, reason: collision with root package name */
        public final /* synthetic */ long f23770a;
        public final /* synthetic */ g5q b;
        public final /* synthetic */ x4q c;

        public a(long j, g5q g5qVar, x4q x4qVar) {
            this.f23770a = j;
            this.b = g5qVar;
            this.c = x4qVar;
        }

        @Override // com.thingclips.smart.sdk.api.IThingDataCallback
        /* JADX INFO: renamed from: onError */
        public final void bdpdqbp(final String str, final String str2) {
            final g5q g5qVar = this.b;
            final x4q x4qVar = this.c;
            final long j = this.f23770a;
            em2.g(new Runnable() { // from class: f5q
                @Override // java.lang.Runnable
                public final void run() {
                    g5q g5qVar2 = g5qVar;
                    long j2 = g5qVar2.i;
                    long j3 = j;
                    if (j3 != j2) {
                        StringBuilder sbA = u29.a(j3, "MatterDeviceRepository => drop stale initFabric error: reqSeq=", ", currentSeq=");
                        sbA.append(g5qVar2.i);
                        xc4.d(sbA.toString());
                        return;
                    }
                    xc4.d("MatterDeviceRepository => init fabric failed: " + str + ", " + str2 + ", proceed fetchNodes");
                    x4qVar.invoke();
                }
            });
        }

        @Override // com.thingclips.smart.sdk.api.IThingDataCallback
        /* JADX INFO: renamed from: onSuccess */
        public final void pdqppqb(Object obj) {
            OpenFabricInfo result = (OpenFabricInfo) obj;
            Intrinsics.checkNotNullParameter(result, "result");
            final g5q g5qVar = this.b;
            final x4q x4qVar = this.c;
            final long j = this.f23770a;
            em2.g(new Runnable() { // from class: e5q
                @Override // java.lang.Runnable
                public final void run() {
                    g5q g5qVar2 = g5qVar;
                    long j2 = g5qVar2.i;
                    long j3 = j;
                    if (j3 == j2) {
                        x4qVar.invoke();
                        return;
                    }
                    StringBuilder sbA = u29.a(j3, "MatterDeviceRepository => drop stale initFabric success: reqSeq=", ", currentSeq=");
                    sbA.append(g5qVar2.i);
                    xc4.d(sbA.toString());
                }
            });
        }
    }

    @Override // com.thingclips.smart.device.list.api.data.minor.ISingleMinorDataRepository
    public final void D(@NotNull HomeItemUIBean data) {
        DeviceCardHint deviceCardHint;
        HashMap map;
        AclSyncStatus aclSyncStatus;
        Intrinsics.checkNotNullParameter(data, "data");
        if (!(data.getDeviceCardHint() instanceof MatterHint) || (deviceCardHint = data.getDeviceCardHint()) == null) {
            return;
        }
        deviceCardHint.setHint(null);
        String strE = qjb.e(data.getId());
        Boolean bool = (Boolean) ((HashMap) this.h.getValue()).get(strE);
        boolean zBooleanValue = bool != null ? bool.booleanValue() : true;
        com.thingclips.smart.device.list.data.manager.a aVarA = a();
        if (aVarA == null || (map = (HashMap) aVarA.e.getValue()) == null || (aclSyncStatus = (AclSyncStatus) map.get(strE)) == null) {
            return;
        }
        if (!zBooleanValue) {
            StringBuilder sbA = lwa.a("MatterDeviceRepository => ", strE, " :: control:false, beyond limit:");
            sbA.append(aclSyncStatus.isOverLimit());
            xc4.d(sbA.toString());
            if (aclSyncStatus.isOverLimit()) {
                deviceCardHint.setHint((String) this.g.getValue());
                return;
            } else {
                deviceCardHint.setHint((String) this.f.getValue());
                return;
            }
        }
        if (((DeviceListConfig) this.b.getValue()).getRelationManager().b() && aclSyncStatus.isOverLimit()) {
            xc4.d("MatterDeviceRepository => " + strE + " :: control:true, beyond limit:true");
            deviceCardHint.setHint((String) this.e.getValue());
        }
    }

    @Override // com.thingclips.smart.device.list.api.data.minor.IMinorDataRepository
    public final void F0(@NotNull ConcurrentHashMap list) {
        DeviceCardHint deviceCardHint;
        HashMap map;
        AclSyncStatus aclSyncStatus;
        Intrinsics.checkNotNullParameter(list, "list");
        if (((IThingMatterDevicePlugin) this.f23769a.getValue()) == null) {
            return;
        }
        for (HomeItemUIBean homeItemUIBean : list.values()) {
            if ((homeItemUIBean.getDeviceCardHint() instanceof MatterHint) && (deviceCardHint = homeItemUIBean.getDeviceCardHint()) != null) {
                deviceCardHint.setHint(null);
                String strE = qjb.e(homeItemUIBean.getId());
                Boolean bool = (Boolean) ((HashMap) this.h.getValue()).get(strE);
                boolean zBooleanValue = bool != null ? bool.booleanValue() : true;
                com.thingclips.smart.device.list.data.manager.a aVarA = a();
                if (aVarA != null && (map = (HashMap) aVarA.e.getValue()) != null && (aclSyncStatus = (AclSyncStatus) map.get(strE)) != null) {
                    if (!zBooleanValue) {
                        StringBuilder sbA = lwa.a("MatterDeviceRepository => ", strE, " :: control:false, beyond limit:");
                        sbA.append(aclSyncStatus.isOverLimit());
                        xc4.d(sbA.toString());
                        if (aclSyncStatus.isOverLimit()) {
                            deviceCardHint.setHint((String) this.g.getValue());
                        } else {
                            deviceCardHint.setHint((String) this.f.getValue());
                        }
                    } else if (((DeviceListConfig) this.b.getValue()).getRelationManager().b() && aclSyncStatus.isOverLimit()) {
                        xc4.d("MatterDeviceRepository => " + strE + " :: control:true, beyond limit:true");
                        deviceCardHint.setHint((String) this.e.getValue());
                    }
                }
            }
        }
    }

    public final com.thingclips.smart.device.list.data.manager.a a() {
        if (this.d == null) {
            this.d = (com.thingclips.smart.device.list.data.manager.a) this.c.invoke();
        }
        return this.d;
    }

    @Override // com.thingclips.smart.device.list.api.data.minor.IMinorDataRepository
    public final int f() {
        return 256;
    }

    @Override // com.thingclips.smart.device.list.api.data.minor.IMinorDataRepository
    @NotNull
    public final String name() {
        return "MatterDeviceRepository";
    }

    @Override // java.lang.Runnable
    public final void run() {
        Lazy lazy = this.f23769a;
        if (((IThingMatterDevicePlugin) lazy.getValue()) == null) {
            return;
        }
        Lazy lazy2 = this.b;
        ArrayList arrayListA = ((DeviceListConfig) lazy2.getValue()).getDataSourceResolver().a(((DeviceListConfig) lazy2.getValue()).getDeviceListDataSourceProvider().a());
        ArrayList arrayList = new ArrayList();
        for (Object obj : arrayListA) {
            if (((DeviceBean) obj).isMatter()) {
                arrayList.add(obj);
            }
        }
        if (arrayList.isEmpty()) {
            return;
        }
        long jA = ((DeviceListConfig) lazy2.getValue()).getRelationManager().a();
        if (jA == 0) {
            return;
        }
        ArrayList arrayList2 = new ArrayList(CollectionsKt.m(arrayList));
        Iterator it = arrayList.iterator();
        while (it.hasNext()) {
            arrayList2.add(((DeviceBean) it.next()).devId);
        }
        Set<String> set = CollectionsKt.toSet(arrayList2);
        Long l = this.k;
        if (l != null && l.longValue() == jA && Intrinsics.areEqual(this.j, set)) {
            xc4.c("MatterDeviceRepository => skip: in-flight request matching homeId=" + jA + ", devIds=" + set);
            return;
        }
        long jLongValue = ((Number) this.o.invoke()).longValue();
        Long l2 = this.m;
        if (l2 != null && l2.longValue() == jA && Intrinsics.areEqual(this.l, set) && jLongValue - this.n < 2000) {
            xc4.c("MatterDeviceRepository => skip: success window reuse (" + (jLongValue - this.n) + "ms < 2000ms) for homeId=" + jA);
            return;
        }
        long j = this.i + 1;
        this.i = j;
        this.j = set;
        this.k = Long.valueOf(jA);
        ArrayList arrayList3 = new ArrayList();
        for (Object obj2 : arrayList) {
            if (((DeviceBean) obj2).isTripartiteMatter()) {
                arrayList3.add(obj2);
            }
        }
        ArrayList arrayList4 = new ArrayList(CollectionsKt.m(arrayList3));
        Iterator it2 = arrayList3.iterator();
        while (it2.hasNext()) {
            arrayList4.add(((DeviceBean) it2.next()).devId);
        }
        x4q x4qVar = new x4q(j, jA, this, arrayList4, set);
        xc4.c("MatterDeviceRepository => init fabric, reqSeq=" + j);
        ((IThingMatterDevicePlugin) lazy.getValue()).getFabricManager().initFabric(vrq.b(), jA, new a(j, this, x4qVar));
    }
}
