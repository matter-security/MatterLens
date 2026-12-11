package com.thingclips.sdk.matter.util;

import android.security.keystore.KeyGenParameterSpec;
import android.text.TextUtils;
import androidx.annotation.RequiresApi;
import chip.devicecontroller.KeypairDelegate;
import com.thingclips.bouncycastle.asn1.x509.SubjectPublicKeyInfo;
import com.thingclips.smart.android.common.utils.L;
import com.thingclips.smart.android.network.util.ECDHEngine;
import defpackage.tf7;
import java.security.KeyPair;
import java.security.KeyPairGenerator;
import java.security.KeyStore;
import java.security.PrivateKey;
import java.security.PublicKey;
import java.security.Signature;
import java.security.spec.ECGenParameterSpec;

/* JADX INFO: loaded from: classes10.dex */
@RequiresApi
public enum OperationalKeypairDelegate implements KeypairDelegate {
    INSTANCE;

    private static final String KEYSTORE_PROVIDER = "AndroidKeyStore";
    public static final String TAG = "OperationalKeypairDelegate";
    private static final String THING_MATTER_OPERATIONAL_KEYPAIR = "OperationalKeypair";
    private KeyStore mStore;
    private PrivateKey privateKey;
    private PublicKey publicKey;

    OperationalKeypairDelegate() {
        try {
            KeyStore keyStore = KeyStore.getInstance("AndroidKeyStore");
            this.mStore = keyStore;
            keyStore.load(null);
            loadKey();
        } catch (Throwable th) {
            th.printStackTrace();
            L.i(TAG, "load key store failed: " + th);
            if (TextUtils.isEmpty(th.getMessage()) || !th.getMessage().contains("AndroidKeyStore not found")) {
                return;
            }
            try {
                L.i(TAG, "AndroidKeyStoreProvider not found, retrying");
                Class.forName("android.security.keystore2.AndroidKeyStoreProvider").getMethod("install", null).invoke(null, null);
                KeyStore keyStore2 = KeyStore.getInstance("AndroidKeyStore");
                this.mStore = keyStore2;
                keyStore2.load(null);
                L.i(TAG, "AndroidKeyStoreProvider installed");
            } catch (Throwable th2) {
                tf7.c("reload keystore failed: ", TAG, th2);
            }
        }
    }

    private synchronized void loadKey() {
        try {
            if (this.mStore.containsAlias(THING_MATTER_OPERATIONAL_KEYPAIR)) {
                this.privateKey = (PrivateKey) this.mStore.getKey(THING_MATTER_OPERATIONAL_KEYPAIR, null);
                this.publicKey = this.mStore.getCertificate(THING_MATTER_OPERATIONAL_KEYPAIR).getPublicKey();
            } else {
                generatePrivateKey();
            }
        } catch (Throwable th) {
            th.printStackTrace();
            L.i(CertifiedUtil.bdpdqbp, th.toString(), th);
        }
    }

    @Override // chip.devicecontroller.KeypairDelegate
    public byte[] createCertificateSigningRequest() throws KeypairDelegate.KeypairException {
        return new byte[0];
    }

    @Override // chip.devicecontroller.KeypairDelegate
    public byte[] ecdsaSignMessage(byte[] bArr) throws KeypairDelegate.KeypairException {
        L.i(CertifiedUtil.bdpdqbp, "OperationalKeypairDelegate ecdsaSignMessage");
        try {
            Signature signature = Signature.getInstance("SHA256withECDSA");
            signature.initSign(this.privateKey);
            signature.update(bArr);
            return signature.sign();
        } catch (Throwable th) {
            th.printStackTrace();
            L.i(CertifiedUtil.bdpdqbp, th.toString(), th);
            return new byte[0];
        }
    }

    @Override // chip.devicecontroller.KeypairDelegate
    public void generatePrivateKey() {
        try {
            L.i(CertifiedUtil.bdpdqbp, "OperationalKeypairDelegate generatePrivateKey");
            if (this.publicKey == null || this.privateKey == null) {
                KeyPairGenerator keyPairGenerator = KeyPairGenerator.getInstance("EC", "AndroidKeyStore");
                keyPairGenerator.initialize(new KeyGenParameterSpec.Builder(THING_MATTER_OPERATIONAL_KEYPAIR, 4).setAlgorithmParameterSpec(new ECGenParameterSpec(ECDHEngine.SECP_256)).setDigests("SHA-256", "SHA-384", "SHA-512").build());
                KeyPair keyPairGenerateKeyPair = keyPairGenerator.generateKeyPair();
                this.privateKey = keyPairGenerateKeyPair.getPrivate();
                this.publicKey = keyPairGenerateKeyPair.getPublic();
            }
        } catch (Throwable th) {
            th.printStackTrace();
            L.i(CertifiedUtil.bdpdqbp, th.toString(), th);
        }
    }

    @Override // chip.devicecontroller.KeypairDelegate
    public byte[] getPublicKey() throws KeypairDelegate.KeypairException {
        L.i(CertifiedUtil.bdpdqbp, "OperationalKeypairDelegate getPublicKey");
        if (this.publicKey == null) {
            loadKey();
        }
        PublicKey publicKey = this.publicKey;
        if (publicKey == null) {
            return null;
        }
        return SubjectPublicKeyInfo.getInstance(publicKey.getEncoded()).getPublicKeyData().getOctets();
    }
}
