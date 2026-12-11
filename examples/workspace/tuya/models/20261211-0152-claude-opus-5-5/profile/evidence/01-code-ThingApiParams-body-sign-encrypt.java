        return this.ecode;
    }

    public String getEncryptPostDataString() {
        String strEncryptWithBase64;
        if (!hasPostData()) {
            return "";
        }
        String string = this.urlGETParams.get(KEY_REQUEST_ID);
        if (TextUtils.isEmpty(string)) {
            string = UUID.randomUUID().toString();
            putParam(KEY_REQUEST_ID, string);
        }
        byte[] encryptoKey = isSessionRequire() ? ThingNetworkSecurity.getEncryptoKey(string, getEcode()) : ThingNetworkSecurity.getEncryptoKey(string, null);
        try {
            String jSONString = hasPostData() ? this.postData.toJSONString() : "";
            if ("3".equals(getEtVersion())) {
                strEncryptWithBase64 = new String(Base64.encodeBase64(AesGcmUtil.encryptBytes2BytesAppendNonce(encryptoKey, jSONString.getBytes(), null)));
            } else {
                AESUtil aESUtil = new AESUtil();
                aESUtil.setALGO("AES");
                aESUtil.setKeyValue(encryptoKey);
                strEncryptWithBase64 = aESUtil.encryptWithBase64(jSONString);
            }
            L.getLogStatus();
            return strEncryptWithBase64;
        } catch (UnsupportedEncodingException e) {
            e.printStackTrace();
            return "";
        } catch (Exception e2) {
            e2.printStackTrace();
            return "";
        }
    }

    public String getEtVersion() {
        return this.ET_VERSION;
    }

    public long getGid() {
        return this.gid;
    }

    public String getH5Token() {
        return this.h5Token;
    }

    public String getHttpMethod() {
        return this.mHttpMethod;
    }

    public Business.ResultListener getListener() {
        return this.listener;
    }

    public PanelParams getPanelParamsBuilder() {
        return this.panelParams;
    }

    public Map<String, String> getPostBody() {
        ConcurrentHashMap concurrentHashMap = new ConcurrentHashMap();
        if (hasPostData()) {
            if (isSignWhitEncryptedBody()) {
                concurrentHashMap.put(KEY_POST, getEncryptPostDataString());
            } else {
                concurrentHashMap.put(KEY_POST, getPostDataString());
            }
        }
        return concurrentHashMap;
    }

    public JSONObject getPostData() {
        return this.postData;
    }

    public String getPostDataString() {
        return hasPostData() ? this.postData.toJSONString() : "";
    }

    public int getPriority() {
        return this.priority;
    }

    @Override // com.thingclips.smart.android.network.request.OKHttpBusinessRequest.ApiRequest
    public Map<String, String> getRequestBody() {
        Map<String, String> postBody = getPostBody();
        if (!TextUtils.isEmpty(getSession())) {
            this.sessionRequire = true;
            postBody.put(KEY_SESSION, getSession());
        }
        ConcurrentHashMap concurrentHashMap = new ConcurrentHashMap(getUrlParams());
        concurrentHashMap.put("time", String.valueOf(TimeStampManager.instance().getCurrentTimeStamp()));
        concurrentHashMap.putAll(postBody);
        postBody.put("sign", ThingApiSignManager.generateSignature(concurrentHashMap, this));
        concurrentHashMap.remove(KEY_POST);
        postBody.putAll(concurrentHashMap);
        return postBody;
    }

    public byte[] getRequestBytes() {
        return this.dataBytes;
    }

    public String getRequestId() {
        return this.urlGETParams.get(KEY_REQUEST_ID);
    }

    @Override // com.thingclips.smart.android.network.request.OKHttpBusinessRequest.ApiRequest
    @JSONField(serialize = false)
    public String getRequestKey() {
        Map<String, String> urlParams = getUrlParams();
        if (isSignWhitEncryptedBody()) {
            this.postData.put(KEY_POST, (Object) getEncryptPostDataString());
        } else {
            this.postData.put(KEY_POST, (Object) getPostDataString());
        }
        return ThingApiSignManager.getRequestKeyBySorted(urlParams);
    }

    public Map<String, String> getRequestSignBody() {
        return getRequestBody();
    }

    public long getRequestTime() {
        return this.requestTime;
    }

    @Override // com.thingclips.smart.android.network.request.OKHttpBusinessRequest.ApiRequest
    public String getRequestUrl() {
        return ThingApiSignManager.getUrlWithQueryString(true, getServerHostUrl(), new HashMap());
    }
