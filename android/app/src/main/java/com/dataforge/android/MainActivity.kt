package com.dataforge.android

import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.util.Base64
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.Image
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.background
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Lock
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.res.painterResource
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
                            Text("Smart Data Generator", style = MaterialTheme.typography.labelSmall)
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
                Modifier
                    .fillMaxSize()
                    .padding(padding)
                    .background(Color(0xFFF5F4EF))
                    .verticalScroll(rememberScrollState())
                    .padding(horizontal = 22.dp, vertical = 18.dp),
                horizontalAlignment = Alignment.CenterHorizontally
            ) {
                Spacer(Modifier.height(22.dp))
                Card(
                    modifier = Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(28.dp),
                    colors = CardDefaults.cardColors(containerColor = Color(0xFFFFFEFB)),
                    border = BorderStroke(1.dp, Color(0xFFE6E3DA)),
                    elevation = CardDefaults.cardElevation(defaultElevation = 2.dp)
                ) {
                    Column(
                        Modifier.fillMaxWidth().padding(horizontal = 24.dp, vertical = 28.dp),
                        horizontalAlignment = Alignment.CenterHorizontally
                    ) {
                        Box(
                            Modifier.size(76.dp).background(Color(0xFFE9F8C9), RoundedCornerShape(23.dp)),
                            contentAlignment = Alignment.Center
                        ) {
                            Image(
                                painter = painterResource(id = R.drawable.dataforge_mark),
                                contentDescription = "DataForge logo",
                                modifier = Modifier.size(52.dp)
                            )
                        }
                        Spacer(Modifier.height(22.dp))
                        Text("Welcome to DataForge", style = MaterialTheme.typography.headlineSmall,
                            fontWeight = FontWeight.Bold, color = Color(0xFF1C1D1A))
                        Spacer(Modifier.height(8.dp))
                        Text(
                            "Your intelligent workspace for discovering, validating and generating datasets.",
                            style = MaterialTheme.typography.bodyMedium,
                            color = Color(0xFF70716B),
                            textAlign = androidx.compose.ui.text.style.TextAlign.Center
                        )
                        Spacer(Modifier.height(22.dp))
                        Surface(
                            modifier = Modifier.fillMaxWidth(),
                            color = if (loading) Color(0xFFF1F2EC) else if (message == "Signed out" || message.startsWith("Sign in")) Color(0xFFF1F2EC) else Color(0xFFFFF0E9),
                            shape = RoundedCornerShape(14.dp)
                        ) {
                            Row(
                                Modifier.padding(horizontal = 14.dp, vertical = 12.dp),
                                verticalAlignment = Alignment.CenterVertically,
                                horizontalArrangement = Arrangement.Center
                            ) {
                                if (loading) CircularProgressIndicator(Modifier.size(17.dp), strokeWidth = 2.dp)
                                else Icon(Icons.Default.Lock, null, tint = Color(0xFF5B8129), modifier = Modifier.size(17.dp))
                                Spacer(Modifier.width(9.dp))
                                Text(
                                    when {
                                        loading -> "Connecting to your workspace…"
                                        message == "Signed out" || message.startsWith("Sign in") -> "Sign in to continue to your workspace"
                                        else -> message
                                    },
                                    style = MaterialTheme.typography.bodySmall,
                                    color = Color(0xFF55574F)
                                )
                            }
                        }
                        Spacer(Modifier.height(22.dp))
                        Button(
                            enabled = !loading,
                            onClick = onStartLogin,
                            modifier = Modifier.fillMaxWidth().height(54.dp),
                            shape = RoundedCornerShape(16.dp),
                            colors = ButtonDefaults.buttonColors(containerColor = Color(0xFF527D22))
                        ) {
                            Text("Continue with Google", fontWeight = FontWeight.SemiBold,
                                style = MaterialTheme.typography.titleMedium)
                        }
                        Spacer(Modifier.height(10.dp))
                        OutlinedButton(
                            enabled = !loading,
                            onClick = { refresh() },
                            modifier = Modifier.fillMaxWidth().height(50.dp),
                            shape = RoundedCornerShape(16.dp),
                            border = BorderStroke(1.dp, Color(0xFFD8D8D1))
                        ) {
                            Icon(Icons.Default.Refresh, null, modifier = Modifier.size(18.dp))
                            Spacer(Modifier.width(8.dp))
                            Text("Retry connection")
                        }
                    }
                }
                Spacer(Modifier.height(18.dp))
                Row(
                    Modifier.fillMaxWidth().padding(horizontal = 8.dp),
                    horizontalArrangement = Arrangement.Center,
                    verticalAlignment = Alignment.CenterVertically
                ) {
                    Icon(Icons.Default.Lock, null, tint = Color(0xFF77796F), modifier = Modifier.size(15.dp))
                    Spacer(Modifier.width(7.dp))
                    Text(
                        "Secure sign-in · Your website and app share the same account",
                        style = MaterialTheme.typography.labelSmall,
                        color = Color(0xFF77796F),
                        textAlign = androidx.compose.ui.text.style.TextAlign.Center
                    )
                }
                Spacer(Modifier.height(24.dp))
            }
        }
    }
}
