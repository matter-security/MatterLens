package com.thingclips.sdk.matterlib;

import android.app.Application;
import android.content.Context;
import android.text.TextUtils;
import com.thingclips.sdk.core.PluginManager;
import com.thingclips.sdk.security.SecureStoreDomainHints;
import com.thingclips.sdk.security.SecuredStore;
import com.thingclips.smart.android.base.ThingSmartSdk;
import com.thingclips.smart.android.base.mmkv.manager.MMKVManager;
import com.thingclips.smart.android.common.utils.L;
import com.thingclips.smart.android.user.api.IBaseUser;

/* JADX INFO: loaded from: classes10.dex */
public class ddbdqbd {
    public static final String bdpdqbp = "thing_matter_kv";
    public static bdpdqbp bppdpdq;
    public static volatile MMKVManager pdqppqb;

    public static final class bdpdqbp implements MMKVManager.MapNameProvider {
        public final Application bdpdqbp;
        public volatile String bppdpdq;
        public final String pdqppqb;

        public bdpdqbp(Application application, String str, String str2) {
            this.bdpdqbp = application;
            this.pdqppqb = str;
            this.bppdpdq = str2;
        }

        @Override // com.thingclips.smart.android.base.mmkv.manager.MMKVManager.MapNameProvider
        public synchronized String getMapName() {
            try {
                String str = null;
                if (!this.pdqppqb.equals(SecureStoreDomainHints.pendingSessionRevision(this.bdpdqbp))) {
                    return null;
                }
                if (this.bppdpdq == null) {
                    String strBdpdqbp = ddbdqbd.bdpdqbp(this.bdpdqbp);
                    if (!this.pdqppqb.equals(SecureStoreDomainHints.pendingSessionRevision(this.bdpdqbp))) {
                        return null;
                    }
                    this.bppdpdq = strBdpdqbp;
                }
                if (this.bppdpdq != null) {
                    str = ddbdqbd.bdpdqbp + this.bppdpdq;
                }
                return str;
            } catch (Throwable th) {
                throw th;
            }
        }
    }

    public static boolean bdpdqbp(MMKVManager mMKVManager) {
        return mMKVManager == pdqppqb;
    }

    public static void bppdpdq(String str, String str2) {
        MMKVManager mMKVManagerPdqppqb = pdqppqb();
        if (mMKVManagerPdqppqb == null) {
            L.w("mmkv", "MMKVManager is null");
        } else {
            mMKVManagerPdqppqb.putString(str, str2);
        }
    }

    public static MMKVManager pdqppqb() {
        MMKVManager mMKVManager;
        Application application = ThingSmartSdk.getApplication();
        String str = null;
        if (application == null) {
            return new MMKVManager((Context) null, bdpdqbp, false);
        }
        String strPendingSessionRevision = SecureStoreDomainHints.pendingSessionRevision(application);
        String strBdpdqbp = bdpdqbp(application);
        String strPendingSessionRevision2 = SecureStoreDomainHints.pendingSessionRevision(application);
        if (strPendingSessionRevision.equals(strPendingSessionRevision2)) {
            str = strBdpdqbp;
        } else {
            strPendingSessionRevision = strPendingSessionRevision2;
        }
        synchronized (ddbdqbd.class) {
            try {
                if (pdqppqb == null || !strPendingSessionRevision.equals(bppdpdq.pdqppqb) || (str != null && bppdpdq.bppdpdq != null && !str.equals(bppdpdq.bppdpdq))) {
                    bdpdqbp bdpdqbpVar = new bdpdqbp(application, strPendingSessionRevision, str);
                    bppdpdq = bdpdqbpVar;
                    pdqppqb = new MMKVManager((Context) application, bdpdqbp, (MMKVManager.MapNameProvider) bdpdqbpVar, false);
                }
                mMKVManager = pdqppqb;
            } catch (Throwable th) {
                throw th;
            }
        }
        return mMKVManager;
    }

    public static String bdpdqbp(Application application) {
        IBaseUser iBaseUser;
        if (application == null || !SecuredStore.isStoreReady() || (iBaseUser = (IBaseUser) PluginManager.service(IBaseUser.class)) == null) {
            return null;
        }
        String uid = iBaseUser.getUid();
        if (!TextUtils.isEmpty(uid)) {
            return uid;
        }
        if (SecureStoreDomainHints.sessionState(application) == SecureStoreDomainHints.SessionState.ABSENT) {
            return "";
        }
        return null;
    }

    public static void bppdpdq() {
        synchronized (ddbdqbd.class) {
            try {
                if (pdqppqb != null) {
                    pdqppqb.clear();
                }
                pdqppqb = null;
                bppdpdq = null;
            } catch (Throwable th) {
                throw th;
            }
        }
    }

    public static String bdpdqbp(String str) {
        MMKVManager mMKVManagerPdqppqb = pdqppqb();
        if (mMKVManagerPdqppqb == null) {
            L.w("mmkv", "MMKVManager is null");
            return "";
        }
        return mMKVManagerPdqppqb.getString(str, "");
    }

    public static String bdpdqbp(String str, String str2) {
        MMKVManager mMKVManagerPdqppqb = pdqppqb();
        if (mMKVManagerPdqppqb == null) {
            L.w("mmkv", "MMKVManager is null");
            return str2;
        }
        return mMKVManagerPdqppqb.getString(str, str2);
    }

    public static boolean bdpdqbp(String str, boolean z) {
        MMKVManager mMKVManagerPdqppqb = pdqppqb();
        if (mMKVManagerPdqppqb == null) {
            L.w("mmkv", "MMKVManager is null");
            return z;
        }
        return mMKVManagerPdqppqb.getBoolean(str, z);
    }

    public static void pdqppqb(String str, String str2) {
        MMKVManager mMKVManagerPdqppqb = pdqppqb();
        if (mMKVManagerPdqppqb == null) {
            L.w("mmkv", "MMKVManager is null");
        } else {
            mMKVManagerPdqppqb.putString(str, str2);
        }
    }

    public static void bdpdqbp() {
        MMKVManager mMKVManagerPdqppqb = pdqppqb();
        if (mMKVManagerPdqppqb == null) {
            L.w("mmkv", "MMKVManager is null");
        } else {
            mMKVManagerPdqppqb.clear();
        }
    }

    public static void pdqppqb(String str, boolean z) {
        MMKVManager mMKVManagerPdqppqb = pdqppqb();
        if (mMKVManagerPdqppqb == null) {
            L.w("mmkv", "MMKVManager is null");
        } else {
            mMKVManagerPdqppqb.putBoolean(str, z);
        }
    }

    public static void pdqppqb(String str) {
        MMKVManager mMKVManagerPdqppqb = pdqppqb();
        if (mMKVManagerPdqppqb == null) {
            L.w("mmkv", "MMKVManager is null");
        } else {
            mMKVManagerPdqppqb.remove(str);
        }
    }
}
