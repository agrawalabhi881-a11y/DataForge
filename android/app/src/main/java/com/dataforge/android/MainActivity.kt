package com.dataforge.android

import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.util.Base64
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.*
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Lock
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import com.dataforge.android.data.DataForgeRepository
import com.dataforge.android.data.TokenStore
import com.dataforge.android.data.User
import kotlinx.coroutines.launch
import retrofit2.HttpException
import java.security.MessageDigest
import java.security.SecureRandom

class MainActivity : ComponentActivity() {
    private var authCallbackUri by mutableStateOf<Uri?>(null)
    private lateinit var repository: DataForgeRepository

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        TokenStore.initialize(applicationContext)
        repository = DataForgeRepository()
        authCallbackUri = intent?.data
        setContent {
            DataForgeTheme {
                DataForgeRoot(
                    repository = repository,
                    callbackUri = authCallbackUri,
                    onCallbackConsumed = { authCallbackUri = null },
                    onStartLogin = { startGoogleLogin() }
                )
            }
        }
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        authCallbackUri = intent.data
    }

    private fun startGoogleLogin() {
        val verifier = randomUrlSafeValue()
        val state = randomUrlSafeValue()
        val challenge = Base64.encodeToString(
            MessageDigest.getInstance("SHA-256").digest(verifier.toByteArray(Charsets.US_ASCII)),
            Base64.URL_SAFE or Base64.NO_PADDING or Base64.NO_WRAP
        )
        TokenStore.savePendingAuth(verifier, state)
        val loginUri = Uri.parse("https://data-forge-nine-gamma.vercel.app/api/v1/auth/mobile/google/login")
            .buildUpon()
            .appendQueryParameter("code_challenge", challenge)
            .appendQueryParameter("state", state)
            .build()
        try {
            startActivity(Intent(Intent.ACTION_VIEW, loginUri))
        } catch (_: Exception) {
            TokenStore.clearPendingAuth()
        }
    }

    private fun randomUrlSafeValue(): String {
        val bytes = ByteArray(32)
        SecureRandom().nextBytes(bytes)
        return Base64.encodeToString(
            bytes,
            Base64.URL_SAFE or Base64.NO_PADDING or Base64.NO_WRAP
        )
    }
}

@Composable
private fun DataForgeTheme(content: @Composable () -> Unit) {
    // DataForge's web workspace is intentionally light regardless of the device theme.
    // Keep the Android app visually consistent with the website reference.
    val scheme = lightColorScheme(
        primary = Color(0xFF527D22),
        onPrimary = Color.White,
        secondary = Color(0xFF6B9636),
        background = Color(0xFFF5F4EF),
        onBackground = Color(0xFF1C1D1A),
        surface = Color(0xFFFFFEFB),
        onSurface = Color(0xFF1C1D1A),
        surfaceVariant = Color(0xFFECEAE3),
        onSurfaceVariant = Color(0xFF6B6D66)
    )
    MaterialTheme(colorScheme = scheme, content = content)
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun DataForgeRoot(
    repository: DataForgeRepository,
    callbackUri: Uri?,
    onCallbackConsumed: () -> Unit,
    onStartLogin: () -> Unit
) {
    var user by remember { mutableStateOf<User?>(null) }
    var message by remember { mutableStateOf("Checking your DataForge account…") }
    var loading by remember { mutableStateOf(true) }
    val scope = rememberCoroutineScope()

    fun refresh() {
        scope.launch {
            loading = true
            try {
                user = repository.currentUser()
                message = "Signed in"
            } catch (e: Exception) {
                user = null
                message = if (e is HttpException && e.code() == 401) {
                    "Sign in with Google to access your DataForge workspace."
                } else {
                    "Unable to reach DataForge: " + (e.message ?: "network error")
                }
            } finally {
                loading = false
            }
        }
    }

    LaunchedEffect(Unit) { if (callbackUri == null) refresh() }

    LaunchedEffect(callbackUri) {
        val uri = callbackUri ?: return@LaunchedEffect
        if (uri.scheme != "dataforge" || uri.host != "auth" || uri.path != "/callback") {
            onCallbackConsumed()
            return@LaunchedEffect
        }
        val code = uri.getQueryParameter("code")
        val returnedState = uri.getQueryParameter("state")
        val pending = TokenStore.pendingAuth()
        if (code.isNullOrBlank() || pending == null || returnedState != pending.second) {
            message = "The sign-in response could not be verified. Please try again."
            TokenStore.clearPendingAuth()
            onCallbackConsumed()
            return@LaunchedEffect
        }
        loading = true
        try {
            val tokens = repository.exchangeMobileCode(code, pending.first)
            TokenStore.saveTokens(tokens.access_token, tokens.refresh_token)
            TokenStore.clearPendingAuth()
            user = repository.currentUser()
            message = "Signed in"
        } catch (e: Exception) {
            user = null
            message = "Sign-in failed: " + (e.message ?: "please try again")
            TokenStore.clearPendingAuth()
        } finally {
            loading = false
            onCallbackConsumed()
        }
    }

    if (user != null) {
        WebParityScreen(repository, user!!) {
            repository.logout()
            user = null
            message = "Signed out"
        }
    } else {
        Scaffold(
            topBar = {
                TopAppBar(
                    title = {
                        Column {
                            Text("DataForge", fontWeight = FontWeight.Bold)
                            Text("Intelligent dataset platform", style = MaterialTheme.typography.labelSmall)
                        }
                    },
                    actions = {
                        IconButton(onClick = { refresh() }) {
                            Icon(Icons.Default.Refresh, contentDescription = "Retry")
                        }
                    }
                )
            }
        ) { padding ->
            Column(
                Modifier.fillMaxSize().padding(padding).padding(24.dp),
                horizontalAlignment = Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.Center
            ) {
                Icon(
                    Icons.Default.Lock,
                    contentDescription = null,
                    tint = MaterialTheme.colorScheme.primary,
                    modifier = Modifier.size(52.dp)
                )
                Spacer(Modifier.height(16.dp))
                Text("Welcome to DataForge", style = MaterialTheme.typography.headlineSmall,
                    fontWeight = FontWeight.Bold)
                Spacer(Modifier.height(12.dp))
                if (loading) CircularProgressIndicator()
                Text(message, style = MaterialTheme.typography.bodyMedium)
                Spacer(Modifier.height(16.dp))
                Button(enabled = !loading, onClick = onStartLogin) {
                    Text("Continue with Google")
                }
                Spacer(Modifier.height(8.dp))
                OutlinedButton(enabled = !loading, onClick = { refresh() }) {
                    Text("Retry connection")
                }
                Spacer(Modifier.height(12.dp))
                Text(
                    "Your Android app uses the same DataForge API and account as the website. Mobile credentials are encrypted on this device.",
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant
                )
            }
        }
    }
}
