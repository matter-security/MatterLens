package defpackage;

import com.thingclips.smart.android.base.ApiParams;
import com.thingclips.smart.android.network.Business;
import com.thingclips.smart.device.info.DeviceInfoBean;
import com.thingclips.smart.device.info.DeviceMatterInfoBean;
import com.thingclips.smart.device.info.IDeviceInfoManager;
import kotlin.jvm.internal.Intrinsics;
import org.jetbrains.annotations.NotNull;
import org.jetbrains.annotations.Nullable;

/* JADX INFO: compiled from: DeviceInfoManager.kt */
/* JADX INFO: loaded from: classes3.dex */
public final class jp70 implements IDeviceInfoManager {

    /* JADX INFO: renamed from: a, reason: collision with root package name */
    @Nullable
    public mo70 f28576a;

    @Override // com.thingclips.smart.device.info.IDeviceInfoManager
    public final void onDestroy() {
        mo70 mo70Var = this.f28576a;
        if (mo70Var != null) {
            mo70Var.onDestroy();
        }
    }

    @Override // com.thingclips.smart.device.info.IDeviceInfoManager
    public final void queryDeviceInfo(@NotNull String devId, @NotNull Business.ResultListener<DeviceInfoBean> listener) {
        Intrinsics.checkNotNullParameter(devId, "deviceId");
        Intrinsics.checkNotNullParameter(listener, "listener");
        mo70 mo70Var = this.f28576a;
        if (mo70Var != null) {
            Intrinsics.checkNotNullParameter(devId, "devId");
            Intrinsics.checkNotNullParameter(listener, "listener");
            ApiParams apiParams = new ApiParams(mo70Var.f32690a, "4.1");
            apiParams.setSessionRequire(true);
            apiParams.putPostData("devId", devId);
            mo70Var.asyncRequest(apiParams, DeviceInfoBean.class, listener);
        }
    }

    @Override // com.thingclips.smart.device.info.IDeviceInfoManager
    public final void queryDeviceMatterInfo(@NotNull String deviceId, @NotNull Business.ResultListener<DeviceMatterInfoBean> listener) {
        Intrinsics.checkNotNullParameter(deviceId, "deviceId");
        Intrinsics.checkNotNullParameter(listener, "listener");
        mo70 mo70Var = this.f28576a;
        if (mo70Var != null) {
            Intrinsics.checkNotNullParameter(deviceId, "deviceId");
            Intrinsics.checkNotNullParameter(listener, "listener");
            ApiParams apiParams = new ApiParams(mo70Var.c, "2.0");
            apiParams.setSessionRequire(true);
            apiParams.putPostData("devId", deviceId);
            mo70Var.asyncRequest(apiParams, DeviceMatterInfoBean.class, listener);
        }
    }

    @Override // com.thingclips.smart.device.info.IDeviceInfoManager
    public final void queryMeshSubDeviceInfo(@NotNull String meshId, @NotNull String devId, @NotNull Business.ResultListener<DeviceInfoBean> listener) {
        Intrinsics.checkNotNullParameter(meshId, "meshId");
        Intrinsics.checkNotNullParameter(devId, "deviceId");
        Intrinsics.checkNotNullParameter(listener, "listener");
        mo70 mo70Var = this.f28576a;
        if (mo70Var != null) {
            Intrinsics.checkNotNullParameter(meshId, "meshId");
            Intrinsics.checkNotNullParameter(devId, "devId");
            Intrinsics.checkNotNullParameter(listener, "listener");
            ApiParams apiParams = new ApiParams(mo70Var.b, "2.1");
            apiParams.setSessionRequire(true);
            apiParams.putPostData("meshId", meshId);
            apiParams.putPostData("devId", devId);
            mo70Var.asyncRequest(apiParams, DeviceInfoBean.class, listener);
        }
    }
}
