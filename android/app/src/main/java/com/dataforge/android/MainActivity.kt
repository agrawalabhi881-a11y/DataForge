package com.dataforge.android

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.isSystemInDarkTheme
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
import com.dataforge.android.data.User
import kotlinx.coroutines.launch
import retrofit2.HttpException

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent { DataForgeTheme { DataForgeRoot(DataForgeRepository()) } }
    }
}

@Composable
private fun DataForgeTheme(content: @Composable () -> Unit) {
    val scheme = if (isSystemInDarkTheme()) darkColorScheme(
        primary = Color(0xFFB7F36B), secondary = Color(0xFF91C95A)
    ) else lightColorScheme(
        primary = Color(0xFF527D22), secondary = Color(0xFF6B9636),
        background = Color(0xFFF7F8F4)
    )
    MaterialTheme(colorScheme = scheme, content = content)
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun DataForgeRoot(repository: DataForgeRepository) {
    var user by remember { mutableStateOf<User?>(null) }
    var message by remember { mutableStateOf("Checking your DataForge session…") }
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
                    "Sign-in is required. The current backend uses browser sessions; a secure Android OAuth handoff must be added before mobile sign-in can work."
                } else {
                    "Unable to reach DataForge: " + (e.message ?: "network error")
                }
            } finally { loading = false }
        }
    }

    LaunchedEffect(Unit) { refresh() }

    if (user != null) {
        WorkspaceScreen(repository, user!!) {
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
                Icon(Icons.Default.Lock, contentDescription = null,
                    tint = MaterialTheme.colorScheme.primary, modifier = Modifier.size(52.dp))
                Spacer(Modifier.height(16.dp))
                Text("Welcome to DataForge", style = MaterialTheme.typography.headlineSmall,
                    fontWeight = FontWeight.Bold)
                Spacer(Modifier.height(12.dp))
                if (loading) CircularProgressIndicator()
                Text(message, style = MaterialTheme.typography.bodyMedium)
                Spacer(Modifier.height(16.dp))
                Button(onClick = { refresh() }) { Text("Retry connection") }
                Spacer(Modifier.height(12.dp))
                Text(
                    "This app connects to the existing DataForge FastAPI service and its PostgreSQL database. It does not use sample data. Mobile Google sign-in will be enabled after the backend's secure one-time OAuth code exchange is implemented.",
                    style = MaterialTheme.typography.bodySmall,
                    color = MaterialTheme.colorScheme.onSurfaceVariant
                )
            }
        }
    }
}
