package com.dataforge.android.data

import android.content.Context
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import android.util.Base64
import org.json.JSONObject
import java.security.KeyStore
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec

object TokenStore {
    private const val PREFS = "dataforge_secure_auth"
    private const val VALUE = "encrypted_payload"
    private const val KEY_ALIAS = "dataforge.mobile.auth.aes"

    @Volatile private var appContext: Context? = null

    fun initialize(context: Context) {
        appContext = context.applicationContext
        getOrCreateKey()
    }

    @Synchronized
    private fun getOrCreateKey(): SecretKey {
        val keyStore = KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
        (keyStore.getKey(KEY_ALIAS, null) as? SecretKey)?.let { return it }
        val generator = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore")
        generator.init(
            KeyGenParameterSpec.Builder(
                KEY_ALIAS,
                KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT
            )
                .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
                .setRandomizedEncryptionRequired(true)
                .build()
        )
        return generator.generateKey()
    }

    private fun preferences() = requireNotNull(appContext) {
        "TokenStore.initialize(context) must be called first"
    }.getSharedPreferences(PREFS, Context.MODE_PRIVATE)

    @Synchronized
    private fun readPayload(): JSONObject {
        val encoded = preferences().getString(VALUE, null) ?: return JSONObject()
        return try {
            val bytes = Base64.decode(encoded, Base64.NO_WRAP)
            val iv = bytes.copyOfRange(0, 12)
            val encrypted = bytes.copyOfRange(12, bytes.size)
            val cipher = Cipher.getInstance("AES/GCM/NoPadding")
            cipher.init(Cipher.DECRYPT_MODE, getOrCreateKey(), GCMParameterSpec(128, iv))
            JSONObject(String(cipher.doFinal(encrypted), Charsets.UTF_8))
        } catch (_: Exception) {
            preferences().edit().remove(VALUE).apply()
            JSONObject()
        }
    }

    @Synchronized
    private fun writePayload(payload: JSONObject) {
        val cipher = Cipher.getInstance("AES/GCM/NoPadding")
        cipher.init(Cipher.ENCRYPT_MODE, getOrCreateKey())
        val encrypted = cipher.doFinal(payload.toString().toByteArray(Charsets.UTF_8))
        val combined = cipher.iv + encrypted
        preferences().edit().putString(VALUE, Base64.encodeToString(combined, Base64.NO_WRAP)).apply()
    }

    @Synchronized fun accessToken(): String? = readPayload().optString("access_token").takeIf { it.isNotBlank() }
    @Synchronized fun refreshToken(): String? = readPayload().optString("refresh_token").takeIf { it.isNotBlank() }

    @Synchronized
    fun saveTokens(accessToken: String, refreshToken: String) {
        val payload = readPayload()
        payload.put("access_token", accessToken)
        payload.put("refresh_token", refreshToken)
        writePayload(payload)
    }

    @Synchronized
    fun clearTokens() {
        val payload = readPayload()
        payload.remove("access_token")
        payload.remove("refresh_token")
        writePayload(payload)
    }

    @Synchronized
    fun savePendingAuth(verifier: String, state: String) {
        val payload = readPayload()
        payload.put("pending_verifier", verifier)
        payload.put("pending_state", state)
        writePayload(payload)
    }

    @Synchronized
    fun pendingAuth(): Pair<String, String>? {
        val payload = readPayload()
        val verifier = payload.optString("pending_verifier")
        val state = payload.optString("pending_state")
        return if (verifier.isNotBlank() && state.isNotBlank()) verifier to state else null
    }

    @Synchronized
    fun clearPendingAuth() {
        val payload = readPayload()
        payload.remove("pending_verifier")
        payload.remove("pending_state")
        writePayload(payload)
    }
}
