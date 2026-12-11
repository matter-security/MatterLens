package com.thingclips.sdk.network;

import android.text.TextUtils;
import com.thingclips.smart.android.common.utils.L;
import com.thingclips.smart.android.common.utils.MD5Util;
import com.thingclips.smart.android.common.utils.StringUtils;
import com.thingclips.smart.android.network.ThingApiParams;
import com.thingclips.smart.android.tangram.model.ConfigPath;
import defpackage.cja;
import defpackage.fol;
import defpackage.p6b;
import defpackage.vy2;
import defpackage.yt8;
import java.net.MalformedURLException;
import java.net.URL;
import java.util.Arrays;
import java.util.Collections;
import java.util.LinkedList;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import kotlin.jvm.internal.Intrinsics;

/* JADX INFO: loaded from: classes10.dex */
public class ThingApiSignManager {
    public static final List<String> bdpdqbp = Arrays.asList("a", "v", ThingApiParams.KEY_LAT, ThingApiParams.KEY_LON, "lang", "deviceId", "appVersion", ThingApiParams.KEY_TTID, ThingApiParams.KEY_H5, ThingApiParams.KEY_H5TOKEN, "os", "clientId", ThingApiParams.KEY_POST, "time", ThingApiParams.KEY_REQUEST_ID, ThingApiParams.KEY_ET, ThingApiParams.KEY_N4H5, ThingApiParams.KEY_SESSION, ThingApiParams.KEY_CHKEY, ThingApiParams.KEY_SP);
    public static final String pdqppqb = "ThingApiSignManager";

    public static String generateSignature(ConcurrentHashMap<String, String> concurrentHashMap, ThingApiParams thingApiParams) {
        return generateSignatureSdk(concurrentHashMap);
    }

    public static String generateSignatureSdk(Map<String, String> map) {
        LinkedList<String> linkedList = new LinkedList(map.keySet());
        Collections.sort(linkedList);
        String strA = "";
        for (String str : linkedList) {
            if (bdpdqbp.contains(str) && !TextUtils.isEmpty(map.get(str))) {
                if (str.equals(ThingApiParams.KEY_POST)) {
                    String str2 = map.get(str);
                    if (!TextUtils.isEmpty(str2)) {
                        map.put(str, postDataMD5Hex(str2));
                    }
                }
                if (!"".equals(strA)) {
                    strA = yt8.a(strA, com.thingclips.sdk.mqtt.pdqppqb.pbpdbqp);
                }
                strA = strA + str + com.thingclips.sdk.mqtt.pdqppqb.pbpdpdp + map.get(str);
            }
        }
        try {
            return dqdbbqp.bdpdqbp().bdpdqbp(strA);
        } catch (Exception e) {
            return vy2.c(e, new StringBuilder("Exception Errorcode "));
        }
    }

    public static String getRequestKeyBySorted(Map<String, String> map) {
        LinkedList<String> linkedList = new LinkedList(map.keySet());
        Collections.sort(linkedList);
        String strA = "";
        for (String str : linkedList) {
            if (!TextUtils.isEmpty(map.get(str))) {
                if (!"".equals(strA)) {
                    strA = yt8.a(strA, com.thingclips.sdk.mqtt.pdqppqb.pbpdbqp);
                }
                strA = strA + str + com.thingclips.sdk.mqtt.pdqppqb.pbpdpdp + map.get(str);
            }
        }
        return MD5Util.md5AsBase64(strA);
    }

    public static String getUrlWithQueryString(boolean z, String str, Map<String, String> map) {
        fol folVarB;
        fol.a aVar;
        if (str == null) {
            return null;
        }
        if (z) {
            str = str.replace(" ", "%20");
        }
        if (map == null) {
            return str;
        }
        Intrinsics.checkNotNullParameter(str, "<this>");
        Intrinsics.checkNotNullParameter(str, "<this>");
        try {
            Intrinsics.checkNotNullParameter(str, "<this>");
            fol.a aVar2 = new fol.a();
            aVar2.e(null, str);
            folVarB = aVar2.b();
        } catch (IllegalArgumentException unused) {
            folVarB = null;
        }
        if (folVarB == null) {
            L.e(pdqppqb, "Business parse url error: ".concat(str));
            return null;
        }
        if ((folVarB.f() ? str.substring(8) : str.substring(7)).contains(ConfigPath.PATH_SEPARATOR)) {
            try {
                URL url = new URL(str);
                aVar = new fol.a();
                aVar.g(url.getPort());
            } catch (MalformedURLException e) {
                e.printStackTrace();
                aVar = new fol.a();
            }
        } else {
            aVar = new fol.a();
        }
        for (Map.Entry<String, String> entry : map.entrySet()) {
            aVar.a(entry.getKey(), entry.getValue());
        }
        for (String pathSegment : folVarB.f) {
            Intrinsics.checkNotNullParameter(pathSegment, "pathSegment");
            Intrinsics.checkNotNullParameter(aVar, "<this>");
            Intrinsics.checkNotNullParameter(pathSegment, "pathSegment");
            p6b.c(aVar, pathSegment, 0, pathSegment.length(), false, false);
        }
        aVar.h(folVarB.f23098a);
        aVar.d(folVarB.d);
        return aVar.b().toString();
    }

    public static String postDataMD5Hex(String str) {
        return !TextUtils.isEmpty(str) ? swapSignString(MD5Util.md5AsBase64(str)) : "";
    }

    public static String swapSignString(String str) {
        String strSubstring = StringUtils.substring(str, 0, 8);
        String strSubstring2 = StringUtils.substring(str, 8, 24);
        return cja.a(StringUtils.substring(strSubstring2, 0, 8), strSubstring, StringUtils.substring(str, 24, 32), StringUtils.substring(strSubstring2, 8, 16));
    }
}
