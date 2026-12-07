package com.dataforge.android.data

data class MobileCodeExchange(
    val code: String,
    val code_verifier: String
)

data class MobileRefreshRequest(val refresh_token: String)
data class MobileLogoutRequest(val refresh_token: String)

data class MobileTokenResponse(
    val access_token: String,
    val refresh_token: String,
    val token_type: String,
    val expires_in: Int,
    val user: User
)
