package com.dataforge.android.data

import com.dataforge.android.BuildConfig
import okhttp3.Authenticator
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import okhttp3.Response
import okhttp3.Route
import org.json.JSONObject
import java.util.concurrent.TimeUnit

class MobileTokenAuthenticator : Authenticator {
    private val refreshClient = OkHttpClient.Builder()
        .connectTimeout(15, TimeUnit.SECONDS)
        .readTimeout(20, TimeUnit.SECONDS)
        .build()

    @Synchronized
    override fun authenticate(route: Route?, response: Response): Request? {
        if (responseCount(response) >= 2) return null
        val path = response.request.url.encodedPath
        if (path.endsWith("/auth/mobile/refresh") ||
            path.endsWith("/auth/mobile/exchange") ||
            path.endsWith("/auth/mobile/logout")
        ) return null

        val refreshToken = TokenStore.refreshToken() ?: return null
        val body = JSONObject().put("refresh_token", refreshToken)
            .toString().toRequestBody("application/json".toMediaType())
        val request = Request.Builder()
            .url(BuildConfig.API_BASE_URL + "auth/mobile/refresh")
            .post(body)
            .build()

        return try {
            refreshClient.newCall(request).execute().use { refreshed ->
                if (!refreshed.isSuccessful) {
                    if (refreshed.code == 401) TokenStore.clearTokens()
                    return null
                }
                val json = JSONObject(refreshed.body?.string().orEmpty())
                val access = json.getString("access_token")
                val rotatedRefresh = json.getString("refresh_token")
                TokenStore.saveTokens(access, rotatedRefresh)
                response.request.newBuilder()
                    .header("Authorization", "Bearer $access")
                    .build()
            }
        } catch (_: Exception) {
            null
        }
    }

    private fun responseCount(response: Response): Int {
        var result = 1
        var prior = response.priorResponse
        while (prior != null) {
            result++
            prior = prior.priorResponse
        }
        return result
    }
}
