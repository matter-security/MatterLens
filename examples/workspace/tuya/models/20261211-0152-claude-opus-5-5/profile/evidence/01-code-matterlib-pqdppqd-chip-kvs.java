package com.thingclips.sdk.matterlib;

import android.content.Context;
import android.text.TextUtils;
import chip.platform.KeyValueStoreManager;
import com.thingclips.sdk.core.PluginManager;
import com.thingclips.smart.android.base.mmkv.manager.MMKVManager;
import com.thingclips.smart.android.base.utils.PreferencesUtil;
import com.thingclips.smart.android.common.utils.ThingUtil;
import com.thingclips.smart.android.network.ThingSmartNetWork;
import com.thingclips.smart.android.user.api.IBaseUser;

/* JADX INFO: loaded from: classes10.dex */
public class pqdppqd implements KeyValueStoreManager {
    public static final String bdpdqbp = "MatterKeyValueStorageManager";
    public static volatile String bppdpdq = "";
    public static volatile MMKVManager pdqppqb;

    public static class bdpdqbp {
        public static final pqdppqd bdpdqbp = new pqdppqd();
    }

    public pqdppqd() {
        bppdpdq();
    }

    public static MMKVManager bppdpdq() {
        IBaseUser iBaseUser = (IBaseUser) PluginManager.service(IBaseUser.class);
        Context appContext = ThingSmartNetWork.getAppContext();
        if (appContext == null) {
            appContext = ThingUtil.getSystemApp();
        }
        if (pdqppqb == null || (iBaseUser != null && !bppdpdq.equals(iBaseUser.getUid()))) {
            synchronized (PreferencesUtil.class) {
                try {
                    if (pdqppqb == null || (iBaseUser != null && !bppdpdq.equals(iBaseUser.getUid()))) {
                        if (iBaseUser == null || !iBaseUser.isLogin()) {
                            bppdpdq = "";
                            pdqppqb = new MMKVManager(appContext, bdpdqbp, false);
                        } else if (!TextUtils.isEmpty(iBaseUser.getUid())) {
                            bppdpdq = iBaseUser.getUid();
                            pdqppqb = new MMKVManager(appContext, bdpdqbp + iBaseUser.getUid(), false);
                        }
                    }
                } catch (Throwable th) {
                    throw th;
                }
            }
        }
        return pdqppqb;
    }

    public static pqdppqd pdqppqb() {
        return bdpdqbp.bdpdqbp;
    }

    public void bdpdqbp() {
        bppdpdq().clear();
    }

    @Override // chip.platform.KeyValueStoreManager
    public void delete(String str) {
        bppdpdq().remove(str);
    }

    @Override // chip.platform.KeyValueStoreManager
    public String get(String str) {
        return bppdpdq().getString(str, null);
    }

    public void qddqppb() {
        synchronized (ddbdqbd.class) {
            pdqppqb = null;
        }
    }

    @Override // chip.platform.KeyValueStoreManager
    public void set(String str, String str2) {
        bppdpdq().putString(str, str2);
    }
}
