package com.dataforge.android

import androidx.compose.foundation.background
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.platform.LocalContext
import android.Manifest
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.content.Context
import android.content.pm.PackageManager
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import android.content.Intent
import android.net.Uri
import android.content.ContentValues
import android.os.Build
import android.os.Environment
import android.provider.MediaStore
import java.io.File
import java.io.FileOutputStream
import com.dataforge.android.data.*
import kotlinx.coroutines.launch
import kotlinx.coroutines.async
import kotlinx.coroutines.coroutineScope

private enum class ForgePage(val label: String, val group: String) {
    DASHBOARD("Dashboard", "Overview"),
    PROJECTS("Projects", "Workspace"),
    PROJECT_DETAIL("Project", "Workspace"),
    CREATE("Create Dataset", "Workspace"),
    DISCOVERY("Data Discovery", "Workspace"),
    PIPELINES("Pipelines", "Workspace"),
    DATASETS("Datasets", "Data Management"),
    DATASET_DETAIL("Dataset details", "Data Management"),
    QUALITY("Quality Reports", "Data Management"),
    INTELLIGENCE("Dataset Intelligence", "Data Management"),
    EXPORTS("Exports", "Data Management"),
    DICTIONARY("Data Dictionary", "Reference"),
    ABOUT("About", "Reference"),
    FEEDBACK("Feedback", "System"),
    SETTINGS("Settings", "System"),
    ACCOUNT("Account", "System"),
    SEARCH("Search", "Search")
}

private val forgeInk = Color(0xFF1C1D1A)
private val forgeCanvas = Color(0xFFF7F5F0)
private val forgeLime = Color(0xFFB6F23C)
private val forgeMuted = Color(0xFF6B6D66)

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun WebParityScreen(repository: DataForgeRepository, user: User, onSignOut: suspend () -> Unit) {
    var page by remember { mutableStateOf(ForgePage.DASHBOARD) }
    val drawerState = rememberDrawerState(DrawerValue.Closed)
    val scope = rememberCoroutineScope()
    var globalError by remember { mutableStateOf<String?>(null) }
    var selectedProjectId by remember { mutableStateOf<Int?>(null) }
    var selectedDatasetId by remember { mutableStateOf<Int?>(null) }
    var globalSearchQuery by remember { mutableStateOf("") }
    // The website keeps the five primary workspace destinations in bottom navigation.
    // Its drawer is reserved for secondary management, reference, and system pages.
    val groups = ForgePage.entries.filter { it != ForgePage.DATASET_DETAIL && it != ForgePage.PROJECT_DETAIL && it != ForgePage.SEARCH }.groupBy { it.group }
    ModalNavigationDrawer(
        drawerState = drawerState,
        drawerContent = {
            ModalDrawerSheet(drawerContainerColor = Color(0xFF16181A), drawerContentColor = Color.White) {
                Row(Modifier.fillMaxWidth().padding(20.dp), verticalAlignment = Alignment.CenterVertically) {
                    Box(Modifier.size(34.dp).background(forgeLime, RoundedCornerShape(8.dp)), Alignment.Center) {
                        Text("D", color = forgeInk, fontWeight = FontWeight.Black)
                    }
                    Spacer(Modifier.width(12.dp))
                    Column {
                        Text("DataForge", fontWeight = FontWeight.Bold, color = Color.White)
                        Text("Intelligent data platform", style = MaterialTheme.typography.labelSmall, color = Color.LightGray)
                    }
                }
                HorizontalDivider(color = Color.White.copy(alpha = .12f))
                LazyColumn(Modifier.weight(1f)) {
                    groups.forEach { (group, entries) ->
                        item {
                            Text(group.uppercase(), Modifier.padding(start = 20.dp, top = 18.dp, bottom = 6.dp),
                                style = MaterialTheme.typography.labelSmall, color = Color(0xFF9B9D96))
                        }
                        items(entries) { entry ->
                            NavigationDrawerItem(
                                label = { Text(entry.label) },
                                selected = page == entry,
                                onClick = { page = entry; globalError = null; scope.launch { drawerState.close() } },
                                modifier = Modifier.padding(horizontal = 10.dp, vertical = 2.dp),
                                colors = NavigationDrawerItemDefaults.colors(
                                    selectedContainerColor = Color(0xFF292D2B),
                                    selectedTextColor = forgeLime,
                                    unselectedTextColor = Color(0xFFE6E7E2)
                                ),
                                icon = {
                                    Icon(when(entry) {
                                        ForgePage.DASHBOARD -> Icons.Default.Dashboard
                                        ForgePage.PROJECTS, ForgePage.PROJECT_DETAIL -> Icons.Default.Folder
                                        ForgePage.CREATE -> Icons.Default.AddBox
                                        ForgePage.DISCOVERY -> Icons.Default.Search
                                        ForgePage.PIPELINES -> Icons.Default.AccountTree
                                        ForgePage.DATASETS, ForgePage.DATASET_DETAIL -> Icons.Default.Storage
                                        ForgePage.QUALITY -> Icons.Default.Verified
                                        ForgePage.INTELLIGENCE -> Icons.Default.Psychology
                                        ForgePage.EXPORTS -> Icons.Default.Download
                                        ForgePage.DICTIONARY -> Icons.Default.MenuBook
                                        ForgePage.ABOUT -> Icons.Default.Info
                                        ForgePage.FEEDBACK -> Icons.Default.Feedback
                                        ForgePage.SETTINGS -> Icons.Default.Settings
                                        ForgePage.ACCOUNT -> Icons.Default.AccountCircle
                                        ForgePage.SEARCH -> Icons.Default.Search
                                    }, contentDescription = null)
                                }
                            )
                        }
                    }
                }
                Column(Modifier.fillMaxWidth().padding(16.dp)) {
                    Text(user.name, color = Color.White, fontWeight = FontWeight.SemiBold)
                    Text(user.email, color = Color.LightGray, style = MaterialTheme.typography.bodySmall)
                }
            }
        }
    ) {
        Scaffold(
            containerColor = forgeCanvas,
            topBar = {
                TopAppBar(
                    title = {
                        Column {
                            Text(page.label, fontWeight = FontWeight.Bold, color = forgeInk)
                            Text("DATAFORGE WORKSPACE", style = MaterialTheme.typography.labelSmall,
                                color = forgeMuted, letterSpacing = androidx.compose.ui.unit.TextUnit.Unspecified)
                        }
                    },
                    navigationIcon = {
                        IconButton(onClick = { scope.launch { drawerState.open() } }) {
                            Icon(Icons.Default.Menu, contentDescription = "Open navigation", tint = forgeInk)
                        }
                    },
                    actions = {
                        IconButton(onClick = { globalSearchQuery = ""; page = ForgePage.SEARCH }) {
                            Icon(Icons.Default.Search, contentDescription = "Search projects and datasets", tint = forgeInk)
                        }
                        Box(Modifier.padding(end = 14.dp).size(30.dp).background(forgeLime, RoundedCornerShape(8.dp)), Alignment.Center) {
                            Text(user.name.take(1).uppercase(), fontWeight = FontWeight.Bold, color = forgeInk)
                        }
                    },
                    colors = TopAppBarDefaults.topAppBarColors(containerColor = forgeCanvas)
                )
            },
            bottomBar = {
                NavigationBar(containerColor = Color(0xFFFFFEFB)) {
                    listOf(ForgePage.DASHBOARD, ForgePage.PROJECTS, ForgePage.CREATE, ForgePage.DISCOVERY, ForgePage.DATASETS).forEach { item ->
                        NavigationBarItem(
                            selected = page == item,
                            onClick = { if (item == ForgePage.CREATE) selectedProjectId = null; page = item; globalError = null },
                            icon = { Icon(when(item) {
                                ForgePage.DASHBOARD -> Icons.Default.Dashboard
                                ForgePage.PROJECTS -> Icons.Default.Folder
                                ForgePage.CREATE -> Icons.Default.AddBox
                                ForgePage.DISCOVERY -> Icons.Default.Search
                                else -> Icons.Default.Storage
                            }, contentDescription = item.label) },
                            label = { Text(if (item == ForgePage.DISCOVERY) "Data" else if (item == ForgePage.CREATE) "Create" else item.label, maxLines = 1) },
                            colors = NavigationBarItemDefaults.colors(selectedIconColor = forgeInk,
                                selectedTextColor = forgeInk, indicatorColor = forgeLime.copy(alpha = .65f))
                        )
                    }
                }
            }
        ) { padding ->
            Column(Modifier.fillMaxSize().padding(padding)) {
                globalError?.let {
                    Surface(color = Color(0xFFFFE7E2), modifier = Modifier.fillMaxWidth()) {
                        Row(Modifier.padding(12.dp), verticalAlignment = Alignment.CenterVertically) {
                            Text(it, Modifier.weight(1f), color = Color(0xFF9B2C20), style = MaterialTheme.typography.bodySmall)
                            TextButton(onClick = { globalError = null }) { Text("Dismiss") }
                        }
                    }
                }
                when(page) {
                    ForgePage.DASHBOARD -> ForgeDashboard(repository, user, onError = { globalError = it })
                    ForgePage.PROJECTS -> ForgeProjects(repository, onOpenProject = { selectedProjectId = it.id; page = ForgePage.PROJECT_DETAIL }, onError = { globalError = it })
                    ForgePage.PROJECT_DETAIL -> selectedProjectId?.let { id ->
                        ForgeProjectDetails(repository, id, onBack = { page = ForgePage.PROJECTS }, onCreateDataset = { selectedProjectId = id; page = ForgePage.CREATE }, onOpenDataset = { selectedDatasetId = it.id; page = ForgePage.DATASET_DETAIL }, onError = { globalError = it })
                    } ?: ForgeProjects(repository, onOpenProject = { selectedProjectId = it.id; page = ForgePage.PROJECT_DETAIL }, onError = { globalError = it })
                    ForgePage.CREATE -> ForgeCreateDataset(repository, initialProjectId = selectedProjectId, onCreated = { page = ForgePage.PROJECT_DETAIL }, onError = { globalError = it })
                    ForgePage.PIPELINES -> ForgePipelines(repository, onError = { globalError = it })
                    ForgePage.DISCOVERY -> ForgeDiscoveryParity(repository, onError = { globalError = it })
                    ForgePage.DATASETS -> ForgeDatasets(repository, onOpenDataset = { selectedDatasetId = it.id; page = ForgePage.DATASET_DETAIL }, onError = { globalError = it })
                    ForgePage.DATASET_DETAIL -> selectedDatasetId?.let { id -> ForgeDatasetDetail(repository, id, onBack = { page = ForgePage.DATASETS }, onError = { globalError = it }) } ?: ForgeDatasets(repository, onOpenDataset = { selectedDatasetId = it.id; page = ForgePage.DATASET_DETAIL }, onError = { globalError = it })
                    ForgePage.QUALITY -> ForgeQualityReports(repository, onError = { globalError = it })
                    ForgePage.INTELLIGENCE -> ForgeIntelligenceParity(repository, onError = { globalError = it })
                    ForgePage.EXPORTS -> ForgeExportsParity(repository, onError = { globalError = it })
                    ForgePage.DICTIONARY -> ForgeDictionaryParity(repository, onError = { globalError = it })
                    ForgePage.ABOUT -> ForgeAboutParity()
                    ForgePage.FEEDBACK -> ForgeFeedbackParity()
                    ForgePage.SETTINGS -> ForgeSettingsParity(user)
                    ForgePage.ACCOUNT -> ForgeAccount(user, onSignOut)
                    ForgePage.SEARCH -> ForgeGlobalSearch(repository, globalSearchQuery, onQueryChange = { globalSearchQuery = it }, onOpenProject = { selectedProjectId = it.id; page = ForgePage.PROJECT_DETAIL }, onOpenDataset = { selectedDatasetId = it.id; page = ForgePage.DATASET_DETAIL }, onError = { globalError = it })
                }
            }
        }
    }
}

@Composable
private fun ForgePageHeader(title: String, subtitle: String) {
    Column(Modifier.fillMaxWidth().padding(horizontal = 18.dp, vertical = 14.dp)) {
        Text(title, style = MaterialTheme.typography.headlineSmall, fontWeight = FontWeight.Bold, color = forgeInk)
        Spacer(Modifier.height(4.dp))
        Text(subtitle, style = MaterialTheme.typography.bodySmall, color = forgeMuted)
    }
}

@Composable
private fun ForgeMetric(label: String, value: String, modifier: Modifier = Modifier) {
    Row(modifier.heightIn(min = 76.dp), verticalAlignment = Alignment.CenterVertically) {
        Box(Modifier.width(3.dp).height(64.dp).background(forgeInk))
        Spacer(Modifier.width(14.dp))
        Column(verticalArrangement = Arrangement.spacedBy(5.dp)) {
            Text(label.uppercase(), style = MaterialTheme.typography.labelMedium,
                color = forgeMuted, letterSpacing = androidx.compose.ui.unit.TextUnit.Unspecified)
            Text(value, style = MaterialTheme.typography.headlineLarge,
                fontWeight = FontWeight.Bold, color = forgeInk)
        }
    }
}

@Composable
private fun DatasetSourceDonut(real: Int, synthetic: Int, mixed: Int) {
    val total = (real + synthetic + mixed).coerceAtLeast(1)
    Box(Modifier.fillMaxWidth().height(220.dp), contentAlignment = Alignment.Center) {
        Canvas(Modifier.size(190.dp)) {
            val stroke = 28.dp.toPx()
            val colors = listOf(forgeInk, Color(0xFFB6F23C), Color(0xFF0F9D6B))
            val values = listOf(real, synthetic, mixed)
            var angle = -90f
            values.forEachIndexed { index, value ->
                if (value > 0) {
                    val sweep = value.toFloat() / total * 360f
                    drawArc(colors[index], angle, sweep, false,
                        style = Stroke(width = stroke, cap = StrokeCap.Butt))
                    angle += sweep
                }
            }
            if (values.all { it == 0 }) {
                drawArc(Color(0xFFE7E6E1), 0f, 360f, false, style = Stroke(width = stroke))
            }
        }
        Column(horizontalAlignment = Alignment.CenterHorizontally) {
            Text((real + synthetic + mixed).toString(), style = MaterialTheme.typography.headlineMedium,
                fontWeight = FontWeight.Bold, color = forgeInk)
            Text("Datasets", style = MaterialTheme.typography.labelSmall, color = forgeMuted)
        }
    }
    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceEvenly) {
        listOf("Real" to real, "Synthetic" to synthetic, "Mixed" to mixed).forEachIndexed { index, item ->
            Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(5.dp)) {
                Box(Modifier.size(8.dp).background(listOf(forgeInk, Color(0xFFB6F23C), Color(0xFF0F9D6B))[index], RoundedCornerShape(4.dp)))
                Text("${item.first} ${item.second}", style = MaterialTheme.typography.labelSmall, color = forgeMuted)
            }
        }
    }
}

@Composable
private fun RequestStatusChart(values: List<Pair<String, Int>>) {
    val maxValue = (values.maxOfOrNull { it.second } ?: 0).coerceAtLeast(1)
    Column(Modifier.fillMaxWidth().padding(horizontal = 4.dp)) {
        Canvas(Modifier.fillMaxWidth().height(170.dp)) {
            val chartBottom = size.height - 8.dp.toPx()
            val chartTop = 8.dp.toPx()
            val chartHeight = chartBottom - chartTop
            (0..3).forEach { step ->
                val y = chartBottom - chartHeight * step / 3f
                drawLine(Color(0xFFE7E5DF), Offset(0f, y), Offset(size.width, y), 1.dp.toPx())
            }
            val slot = size.width / values.size
            values.forEachIndexed { index, item ->
                val barHeight = chartHeight * item.second / maxValue.toFloat()
                val left = slot * index + slot * .28f
                val width = slot * .44f
                if (item.second > 0) {
                    drawRoundRect(forgeInk, Offset(left, chartBottom - barHeight),
                        androidx.compose.ui.geometry.Size(width, barHeight), cornerRadius = androidx.compose.ui.geometry.CornerRadius(5.dp.toPx()))
                }
            }
        }
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
            values.forEach { (label, count) ->
                Column(Modifier.weight(1f), horizontalAlignment = Alignment.CenterHorizontally) {
                    Text(count.toString(), style = MaterialTheme.typography.labelMedium, color = forgeInk)
                    Text(label, style = MaterialTheme.typography.labelSmall, color = forgeMuted, maxLines = 1)
                }
            }
        }
    }
}

@Composable
private fun ForgeDashboard(repository: DataForgeRepository, user: User, onError: (String) -> Unit) {
    var stats by remember { mutableStateOf<DashboardStats?>(null) }
    var projects by remember { mutableStateOf<List<Project>>(emptyList()) }
    var requests by remember { mutableStateOf<List<DatasetRequest>>(emptyList()) }
    var datasets by remember { mutableStateOf<List<Dataset>>(emptyList()) }
    var loading by remember { mutableStateOf(true) }
    var reloadKey by remember { mutableIntStateOf(0) }

    LaunchedEffect(reloadKey) {
        loading = true
        try {
            stats = repository.dashboard()
            projects = repository.projects()
            requests = repository.requests()
            datasets = repository.datasets()
        } catch (e: Exception) {
            onError(e.message ?: "Dashboard could not load")
        } finally {
            loading = false
        }
    }

    val totalDatasets = stats?.datasets?.values?.sum() ?: 0
    val processingRequests = stats?.requests?.get("processing") ?: 0
    val requestStates = listOf("pending", "processing", "completed", "failed", "cancelled")
    val sourceStates = listOf("real", "synthetic", "mixed")
    val maxRequestCount = (requestStates.maxOfOrNull { stats?.requests?.get(it) ?: 0 } ?: 0).coerceAtLeast(1)
    val maxSourceCount = (sourceStates.maxOfOrNull { stats?.datasets?.get(it) ?: 0 } ?: 0).coerceAtLeast(1)

    LazyColumn(contentPadding = PaddingValues(bottom = 24.dp)) {
        item {
            Column(Modifier.fillMaxWidth().padding(horizontal = 18.dp, vertical = 16.dp)) {
                Text("Dashboard", style = MaterialTheme.typography.headlineMedium,
                    fontWeight = FontWeight.Bold, color = forgeInk)
                Text(
                    (user.name.takeIf { it.isNotBlank() }?.let { "$it · " } ?: "") +
                        "Your DataForge workspace overview.",
                    style = MaterialTheme.typography.bodySmall, color = forgeMuted
                )
            }
        }
        if (loading) item {
            LinearProgressIndicator(
                Modifier.fillMaxWidth().padding(horizontal = 18.dp),
                color = Color(0xFF0F9D6B)
            )
        }
        if (!loading && stats == null) item {
            Card(
                Modifier.fillMaxWidth().padding(horizontal = 16.dp),
                colors = CardDefaults.cardColors(containerColor = Color(0xFFFFFEFB)),
                border = androidx.compose.foundation.BorderStroke(1.dp, Color(0xFFE5E2DA))
            ) {
                Column(Modifier.padding(16.dp)) {
                    Text("Could not load the dashboard.", color = forgeInk)
                    TextButton(onClick = { reloadKey++ }) { Text("Retry") }
                }
            }
        }
        stats?.let { s ->
            item {
                Column(Modifier.padding(horizontal = 18.dp)) {
                    Row(horizontalArrangement = Arrangement.spacedBy(22.dp)) {
                        ForgeMetric("Total datasets", totalDatasets.toString(), Modifier.weight(1f))
                        ForgeMetric("Processing requests", processingRequests.toString(), Modifier.weight(1f))
                    }
                    Spacer(Modifier.height(24.dp))
                    Row(horizontalArrangement = Arrangement.spacedBy(22.dp)) {
                        ForgeMetric("Dataset records", "%,d".format(s.total_dataset_records), Modifier.weight(1f))
                        ForgeMetric("Exports", s.exports.toString(), Modifier.weight(1f))
                    }
                }
            }
            item { ForgeSectionTitle("Dataset sources") }
            item {
                Card(Modifier.fillMaxWidth().padding(horizontal = 16.dp),
                    colors = CardDefaults.cardColors(containerColor = Color(0xFFFFFEFB)),
                    shape = RoundedCornerShape(10.dp),
                    border = androidx.compose.foundation.BorderStroke(1.dp, Color(0xFFE5E2DA))) {
                    Column(Modifier.padding(16.dp)) {
                        DatasetSourceDonut(s.datasets["real"] ?: 0, s.datasets["synthetic"] ?: 0, s.datasets["mixed"] ?: 0)
                    }
                }
            }
            item { ForgeSectionTitle("Request statuses") }
            item {
                Card(Modifier.fillMaxWidth().padding(horizontal = 16.dp),
                    colors = CardDefaults.cardColors(containerColor = Color(0xFFFFFEFB)),
                    shape = RoundedCornerShape(10.dp),
                    border = androidx.compose.foundation.BorderStroke(1.dp, Color(0xFFE5E2DA))) {
                    Column(Modifier.padding(16.dp)) {
                        RequestStatusChart(listOf("Pending" to (s.requests["pending"] ?: 0),
                            "Completed" to (s.requests["completed"] ?: 0), "Cancelled" to (s.requests["cancelled"] ?: 0)))
                    }
                }
            }
        }
        item { ForgeSectionTitle("Recent requests") }
        if (requests.isEmpty() && !loading) item { ForgeEmpty("No requests created yet.") }
        items(requests.take(4), key = { it.id }) { req ->
            ForgeRecordCard(
                "Request #${req.id} · ${req.domain}",
                "${req.record_count.toString().replace(Regex("(\\\\d)(?=(\\\\d{3})+$)"), "$1,")} records",
                req.created_at.take(10), req.status
            )
        }
        item { ForgeSectionTitle("Recent projects") }
        if (projects.isEmpty() && !loading) item { ForgeEmpty("No projects created yet.") }
        items(projects.take(4), key = { it.id }) { project ->
            ForgeRecordCard(
                project.name,
                project.description ?: "No description",
                "Created ${project.created_at.take(10)}", project.status
            )
        }
        item { ForgeSectionTitle("Recent datasets") }
        if (datasets.isEmpty() && !loading) item { ForgeEmpty("No datasets generated yet.") }
        items(datasets.take(4), key = { it.id }) { dataset ->
            ForgeRecordCard(
                dataset.name,
                "${dataset.domain} · ${dataset.record_count} records · ${dataset.file_format.uppercase()}",
                "${dataset.source_type.replaceFirstChar { it.uppercase() }} source",
                dataset.quality_status
            )
        }
        item {
            TextButton(
                onClick = { reloadKey++ },
                modifier = Modifier.fillMaxWidth().padding(top = 8.dp)
            ) { Icon(Icons.Default.Refresh, contentDescription = null); Spacer(Modifier.width(6.dp)); Text("Refresh dashboard") }
        }
    }
}

@Composable
private fun ForgeSectionTitle(title: String) {
    Text(title, Modifier.padding(start = 18.dp, top = 22.dp, bottom = 8.dp), fontWeight = FontWeight.SemiBold, color = forgeInk)
}

@Composable
private fun ForgeEmpty(message: String) {
    Text(message, Modifier.fillMaxWidth().padding(horizontal = 18.dp, vertical = 18.dp), color = forgeMuted)
}

@Composable
private fun ForgeRecordCard(title: String, subtitle: String, detail: String, status: String) {
    Card(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 5.dp),
        colors = CardDefaults.cardColors(containerColor = Color(0xFFFFFEFB)),
        shape = RoundedCornerShape(12.dp), border = androidx.compose.foundation.BorderStroke(1.dp, Color(0xFFE5E2DA))) {
        Row(Modifier.fillMaxWidth().padding(14.dp), verticalAlignment = Alignment.CenterVertically) {
            Column(Modifier.weight(1f)) {
                Text(title, fontWeight = FontWeight.SemiBold, color = forgeInk)
                Text(subtitle, style = MaterialTheme.typography.bodySmall, color = forgeMuted)
                Text(detail, style = MaterialTheme.typography.labelSmall, color = forgeMuted)
            }
            Surface(color = if(status.lowercase() in listOf("completed","active","passed","ready")) Color(0xFFE6F3D8) else Color(0xFFF0EEE8),
                shape = RoundedCornerShape(20.dp)) {
                Text(status.replace('_',' '), Modifier.padding(horizontal = 10.dp, vertical = 5.dp),
                    style = MaterialTheme.typography.labelSmall, color = forgeInk)
            }
        }
    }
}

@Composable
private fun ForgeProjects(
    repository: DataForgeRepository,
    onOpenProject: (Project) -> Unit,
    onError: (String) -> Unit
) {
    val scope = rememberCoroutineScope()
    var projects by remember { mutableStateOf<List<Project>>(emptyList()) }
    var search by remember { mutableStateOf("") }
    var showCreate by remember { mutableStateOf(false) }
    var name by remember { mutableStateOf("") }
    var description by remember { mutableStateOf("") }
    var loading by remember { mutableStateOf(true) }
    var saving by remember { mutableStateOf(false) }
    var deleting by remember { mutableStateOf<Int?>(null) }
    var confirmDelete by remember { mutableStateOf<Project?>(null) }
    suspend fun load() {
        loading = true
        try { projects = repository.projects() }
        catch (e: Exception) { onError(e.message ?: "Unable to load projects") }
        finally { loading = false }
    }
    LaunchedEffect(Unit) { load() }
    val visible = projects.filter {
        search.isBlank() || (it.name + " " + it.description.orEmpty() + " " + it.status).contains(search.trim(), true)
    }
    LazyColumn(contentPadding = PaddingValues(bottom = 24.dp)) {
        item { ForgePageHeader("Projects", "Organize dataset creation workspaces and track their outputs") }
        item {
            Row(Modifier.fillMaxWidth().padding(horizontal = 16.dp), horizontalArrangement = Arrangement.End) {
                Button(onClick = { showCreate = true }, colors = ButtonDefaults.buttonColors(containerColor = forgeInk), shape = RoundedCornerShape(9.dp)) {
                    Icon(Icons.Default.Add, null, tint = Color.White); Spacer(Modifier.width(6.dp)); Text("New project", color = Color.White)
                }
            }
        }
        item {
            OutlinedTextField(search, { search = it }, Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 10.dp),
                placeholder = { Text("Search projects by name, description, or status") },
                leadingIcon = { Icon(Icons.Default.Search, null) }, singleLine = true)
            Text(if (loading) "Loading projects…" else "${visible.size} of ${projects.size} projects",
                Modifier.padding(horizontal = 18.dp), color = forgeMuted, style = MaterialTheme.typography.labelSmall)
        }
        if (loading) item { LinearProgressIndicator(Modifier.fillMaxWidth().padding(16.dp)) }
        if (!loading && visible.isEmpty()) item {
            ForgeEmpty(if (projects.isEmpty()) "No projects yet. Create your first DataForge project." else "No matching projects. Try another search.")
        }
        items(visible, key = { it.id }) { p ->
            Card(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 7.dp),
                colors = CardDefaults.cardColors(containerColor = Color(0xFFFFFEFB)),
                border = androidx.compose.foundation.BorderStroke(1.dp, Color(0xFFE5E2DA)),
                shape = RoundedCornerShape(14.dp)) {
                Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(9.dp)) {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Box(Modifier.size(42.dp).background(Color(0xFFF1F0EA), RoundedCornerShape(10.dp)), Alignment.Center) {
                            Icon(Icons.Default.Folder, null, tint = forgeMuted, modifier = Modifier.size(22.dp))
                        }
                        Spacer(Modifier.width(10.dp))
                        Column(Modifier.weight(1f)) {
                            Text(p.name, fontWeight = FontWeight.SemiBold, style = MaterialTheme.typography.titleMedium)
                            Text("Project #${p.id}", color = forgeMuted, style = MaterialTheme.typography.labelSmall)
                        }
                        Surface(color = if (p.status == "active") Color(0xFFEAF5D8) else Color(0xFFF0EEE8), shape = RoundedCornerShape(30.dp)) {
                            Text(p.status.replaceFirstChar { it.uppercase() }, Modifier.padding(horizontal = 10.dp, vertical = 5.dp),
                                color = forgeInk, style = MaterialTheme.typography.labelSmall)
                        }
                    }
                    Text(p.description?.takeIf { it.isNotBlank() } ?: "No description provided.",
                        color = forgeMuted, style = MaterialTheme.typography.bodySmall, maxLines = 3)
                    HorizontalDivider(color = Color(0xFFE7E5DF))
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Text("Created " + p.created_at.take(10), color = forgeMuted, style = MaterialTheme.typography.labelSmall, modifier = Modifier.weight(1f))
                        IconButton(onClick = { confirmDelete = p }, enabled = deleting == null) {
                            Icon(Icons.Default.DeleteOutline, contentDescription = "Delete project", tint = Color(0xFFB5473C))
                        }
                        Box(Modifier.size(38.dp).background(forgeLime, RoundedCornerShape(50)), contentAlignment = Alignment.Center) {
                            IconButton(onClick = { onOpenProject(p) }) { Icon(Icons.Default.ArrowForward, contentDescription = "Open project", tint = forgeInk) }
                        }
                    }
                }
            }
        }
    }
    if (showCreate) {
        AlertDialog(onDismissRequest = { if (!saving) showCreate = false },
            title = { Text("Create project") },
            text = {
                Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    OutlinedTextField(name, { name = it.take(150) }, label = { Text("Project name") }, singleLine = true, modifier = Modifier.fillMaxWidth())
                    OutlinedTextField(description, { description = it.take(2000) }, label = { Text("Project description (optional)") }, minLines = 3, modifier = Modifier.fillMaxWidth())
                }
            },
            confirmButton = { TextButton(enabled = name.isNotBlank() && !saving, onClick = {
                scope.launch { saving = true; try { repository.createProject(name.trim(), description.trim().ifBlank { null }); name = ""; description = ""; showCreate = false; load() }
                catch (e: Exception) { onError(e.message ?: "Project creation failed") } finally { saving = false } }
            }) { Text(if (saving) "Creating…" else "Create project") } },
            dismissButton = { TextButton(enabled = !saving, onClick = { showCreate = false }) { Text("Cancel") } })
    }
    confirmDelete?.let { p ->
        AlertDialog(onDismissRequest = { confirmDelete = null }, title = { Text("Delete project?") },
            text = { Text("Delete \"${p.name}\" and all datasets, requests, and reports inside it? This cannot be undone.") },
            confirmButton = { TextButton(onClick = {
                scope.launch { deleting = p.id; try { repository.deleteProject(p.id); projects = projects.filterNot { it.id == p.id }; confirmDelete = null }
                catch (e: Exception) { onError(e.message ?: "Project deletion failed"); confirmDelete = null }
                finally { deleting = null } }
            }) { Text("Delete", color = Color(0xFFB5473C)) } },
            dismissButton = { TextButton(onClick = { confirmDelete = null }) { Text("Cancel") } })
    }
}

@Composable
private fun ForgeProjectDetails(
    repository: DataForgeRepository,
    projectId: Int,
    onBack: () -> Unit,
    onCreateDataset: () -> Unit,
    onOpenDataset: (Dataset) -> Unit,
    onError: (String) -> Unit
) {
    var project by remember { mutableStateOf<Project?>(null) }
    var datasets by remember { mutableStateOf<List<Dataset>>(emptyList()) }
    var requests by remember { mutableStateOf<List<DatasetRequest>>(emptyList()) }
    var loading by remember { mutableStateOf(true) }
    var refresh by remember { mutableIntStateOf(0) }
    LaunchedEffect(projectId, refresh) {
        loading = true
        try {
            val p = repository.project(projectId)
            val ds = repository.datasets(projectId = projectId)
            val rs = repository.requests(projectId = projectId)
            project = p; datasets = ds; requests = rs
        } catch (e: Exception) { onError(e.message ?: "Unable to load this project workspace") }
        finally { loading = false }
    }
    val p = project
    LazyColumn(contentPadding = PaddingValues(bottom = 24.dp)) {
        item {
            Row(Modifier.fillMaxWidth().padding(horizontal = 18.dp, vertical = 10.dp), verticalAlignment = Alignment.CenterVertically) {
                TextButton(onClick = onBack) { Icon(Icons.Default.ArrowBack, null); Text("Projects") }
                Spacer(Modifier.weight(1f))
                IconButton(onClick = { refresh++ }) { Icon(Icons.Default.Refresh, "Refresh project") }
            }
        }
        item { ForgePageHeader(p?.name ?: "Project overview", p?.description?.takeIf { it.isNotBlank() } ?: "Project overview and generated data overview") }
        item {
            Row(Modifier.fillMaxWidth().padding(horizontal = 16.dp), horizontalArrangement = Arrangement.End) {
                Button(onClick = onCreateDataset, colors = ButtonDefaults.buttonColors(containerColor = forgeInk)) {
                    Icon(Icons.Default.Add, null, tint = Color.White); Spacer(Modifier.width(6.dp)); Text("Create dataset", color = Color.White)
                }
            }
        }
        if (loading) item { LinearProgressIndicator(Modifier.fillMaxWidth().padding(16.dp)) }
        if (p != null) {
            item {
                Row(Modifier.fillMaxWidth().padding(horizontal = 12.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    ForgeProjectMetric("Project status", p.status, Modifier.weight(1f))
                    ForgeProjectMetric("Datasets", datasets.size.toString(), Modifier.weight(1f))
                    ForgeProjectMetric("Requests", requests.size.toString(), Modifier.weight(1f))
                }
            }
            item { ForgeSectionTitle("Datasets · ${datasets.size}") }
            if (!loading && datasets.isEmpty()) item { ForgeEmpty("No datasets have been created in this project yet.") }
            items(datasets, key = { "pd-${it.id}" }) { ds ->
                Card(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 5.dp).clickable { onOpenDataset(ds) }, colors = CardDefaults.cardColors(containerColor = Color(0xFFFFFEFB)), border = androidx.compose.foundation.BorderStroke(1.dp, Color(0xFFE5E2DA))) {
                    Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(5.dp)) {
                        Row(verticalAlignment = Alignment.CenterVertically) { Text(ds.name, Modifier.weight(1f), fontWeight = FontWeight.SemiBold); Text(ds.quality_status, color = forgeMuted, style = MaterialTheme.typography.labelSmall) }
                        Text("${ds.dataset_code ?: "Dataset #${ds.id}"} · ${ds.domain} · ${ds.record_count.toString().reversed().chunked(3).joinToString(",").reversed()} records", color = forgeMuted, style = MaterialTheme.typography.bodySmall)
                        Text("${ds.file_format.uppercase()} · ${ds.source_type} · ${ds.stage}", color = forgeMuted, style = MaterialTheme.typography.labelSmall)
                    }
                }
            }
            item { ForgeSectionTitle("Dataset requests · ${requests.size}") }
            if (!loading && requests.isEmpty()) item { ForgeEmpty("No dataset requests have been submitted in this project yet.") }
            items(requests, key = { "pr-${it.id}" }) { req ->
                Card(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 5.dp), colors = CardDefaults.cardColors(containerColor = Color(0xFFFFFEFB)), border = androidx.compose.foundation.BorderStroke(1.dp, Color(0xFFE5E2DA))) {
                    Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                        Row(verticalAlignment = Alignment.CenterVertically) { Text("Request #${req.id}", Modifier.weight(1f), fontWeight = FontWeight.SemiBold); Text(req.status, color = forgeMuted, style = MaterialTheme.typography.labelSmall) }
                        Text(req.requirements, maxLines = 3, color = forgeMuted, style = MaterialTheme.typography.bodySmall)
                        Text("${req.domain} · ${req.record_count} records · ${req.output_format.uppercase()}", color = forgeMuted, style = MaterialTheme.typography.labelSmall)
                    }
                }
            }
        } else if (!loading) item { ForgeEmpty("Project details are unavailable.") }
    }
}

@Composable
private fun ForgeProjectMetric(label: String, value: String, modifier: Modifier = Modifier) {
    Card(modifier, colors = CardDefaults.cardColors(containerColor = Color(0xFFFFFEFB)), border = androidx.compose.foundation.BorderStroke(1.dp, Color(0xFFE5E2DA))) {
        Column(Modifier.padding(12.dp)) { Text(label, color = forgeMuted, style = MaterialTheme.typography.labelSmall); Text(value, fontWeight = FontWeight.Bold, style = MaterialTheme.typography.titleLarge) }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun ForgeCreateDataset(
    repository: DataForgeRepository,
    initialProjectId: Int?,
    onCreated: () -> Unit,
    onError: (String) -> Unit
) {
    val context = LocalContext.current
    val prefs = remember { context.getSharedPreferences("dataforge_workspace_preferences", android.content.Context.MODE_PRIVATE) }
    val scope = rememberCoroutineScope()
    var projects by remember { mutableStateOf<List<Project>>(emptyList()) }
    var projectId by remember { mutableStateOf(initialProjectId) }
    var domain by remember { mutableStateOf("phishing") }
    var count by remember { mutableStateOf("50000") }
    var requirements by remember { mutableStateOf("") }
    var strategy by remember { mutableStateOf(prefs.getString("default_strategy", "adaptive") ?: "adaptive") }
    var format by remember { mutableStateOf(prefs.getString("default_format", "csv") ?: "csv") }
    var created by remember { mutableStateOf<DatasetRequest?>(null) }
    var confirmRun by remember { mutableStateOf(false) }
    var loading by remember { mutableStateOf(true) }
    var saving by remember { mutableStateOf(false) }
    var error by remember { mutableStateOf<String?>(null) }
    LaunchedEffect(Unit) {
        try { projects = repository.projects().filter { it.status == "active" } }
        catch (e: Exception) { error = e.message ?: "Unable to load projects" }
        finally { loading = false }
    }
    val domains = listOf("phishing" to "Phishing URLs", "attack_logs" to "Attack Logs", "vulnerable_code" to "Vulnerable Code", "user_behavior" to "User Behavior")
    val strategies = listOf(
        Triple("adaptive", "Adaptive", "Let DataForge decide based on real-data coverage and quality."),
        Triple("real_only", "Real Data Only", "Use acquired real records without synthetic generation."),
        Triple("synthetic_only", "Synthetic Only", "Generate synthetic records without acquiring real datasets."),
        Triple("real_plus_synthetic", "Mixed Data", "Combine real and synthetic records to meet the target.")
    )
    // Start dataset creation with project selection. Project overviews pass an ID and skip this step.
    if (projectId == null) {
        LazyColumn(contentPadding = PaddingValues(bottom = 28.dp)) {
            item { ForgePageHeader("Create Dataset", "First, choose the project this dataset belongs to") }
            if (loading) item { LinearProgressIndicator(Modifier.fillMaxWidth().padding(horizontal = 18.dp)) }
            error?.let { message -> item { Text(message, Modifier.padding(horizontal = 18.dp), color = Color(0xFFB42318)) } }
            if (!loading && projects.isEmpty()) item { ForgeEmpty("No active projects found. Create a project before creating a dataset.") }
            items(projects, key = { "select-project-${it.id}" }) { p ->
                Card(
                    Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 6.dp).clickable { projectId = p.id },
                    colors = CardDefaults.cardColors(containerColor = Color(0xFFFFFEFB)),
                    border = androidx.compose.foundation.BorderStroke(1.dp, Color(0xFFE5E2DA)),
                    shape = RoundedCornerShape(13.dp)
                ) {
                    Row(Modifier.fillMaxWidth().padding(16.dp), verticalAlignment = Alignment.CenterVertically) {
                        Icon(Icons.Default.Folder, null, tint = Color(0xFF527D22), modifier = Modifier.size(28.dp))
                        Spacer(Modifier.width(12.dp))
                        Column(Modifier.weight(1f)) {
                            Text(p.name, fontWeight = FontWeight.SemiBold, color = forgeInk)
                            Text(p.description?.takeIf { it.isNotBlank() } ?: "No description", color = forgeMuted, style = MaterialTheme.typography.bodySmall, maxLines = 2)
                            Text("Project #${p.id} · ${p.status}", color = forgeMuted, style = MaterialTheme.typography.labelSmall)
                        }
                        Icon(Icons.Default.ChevronRight, null, tint = forgeMuted)
                    }
                }
            }
        }
        return
    }
    if (confirmRun && created != null) AlertDialog(
        onDismissRequest = { confirmRun = false },
        title = { Text("Start dataset pipeline?") },
        text = { Text("This will begin processing Request #${created!!.id}.") },
        confirmButton = { TextButton(onClick = {
            confirmRun = false
            scope.launch { saving = true; try { created = repository.runRequest(created!!.id); error = null } catch (e: Exception) { error = e.message ?: "Pipeline could not start" } finally { saving = false } }
        }) { Text("Start pipeline") } },
        dismissButton = { TextButton(onClick = { confirmRun = false }) { Text("Cancel") } }
    )
    LazyColumn(contentPadding = PaddingValues(bottom = 28.dp)) {
        item { ForgePageHeader("Create Dataset", "Submit a natural-language dataset request to DataForge") }
        if (created != null) item {
            Card(Modifier.fillMaxWidth().padding(horizontal = 16.dp), colors = CardDefaults.cardColors(containerColor = Color(0xFFEAF5D8))) {
                Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text("Request #${created!!.id} created", fontWeight = FontWeight.SemiBold)
                    Text("Status: ${created!!.status} · ${created!!.record_count} records")
                    if (created!!.status == "pending") Button(enabled = !saving, onClick = {
                        if (prefs.getBoolean("confirm_before_run", true)) confirmRun = true
                        else scope.launch { saving = true; try { created = repository.runRequest(created!!.id) } catch (e: Exception) { error = e.message ?: "Pipeline could not start" } finally { saving = false } }
                    }, colors = ButtonDefaults.buttonColors(containerColor = forgeInk)) { Text(if (saving) "Starting…" else "Start pipeline", color = Color.White) }
                    TextButton(onClick = onCreated) { Text("Back to project") }
                }
            }
        }
        if (error != null) item { Text(error!!, Modifier.padding(horizontal = 18.dp), color = Color(0xFFB42318), style = MaterialTheme.typography.bodySmall) }
        item {
            Card(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 8.dp), colors = CardDefaults.cardColors(containerColor = Color(0xFFFFFEFB)), border = androidx.compose.foundation.BorderStroke(1.dp, Color(0xFFE5E2DA)), shape = RoundedCornerShape(14.dp)) {
                Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(15.dp)) {
                    Text("Dataset requirements", fontWeight = FontWeight.SemiBold, style = MaterialTheme.typography.titleMedium)
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Column(Modifier.weight(1f)) {
                            Text("Project", style = MaterialTheme.typography.labelLarge, fontWeight = FontWeight.Medium)
                            Text(projects.firstOrNull { it.id == projectId }?.name ?: "Selected project", color = forgeMuted, style = MaterialTheme.typography.bodySmall)
                        }
                        TextButton(onClick = { projectId = null; created = null; error = null }) { Text("Change project") }
                    }
                    Text("Domain", style = MaterialTheme.typography.labelLarge, fontWeight = FontWeight.Medium)
                    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                        domains.chunked(2).forEach { pair ->
                            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                pair.forEach { (value, label) ->
                                    val selected = domain == value
                                    Card(Modifier.weight(1f).clickable { domain = value }, colors = CardDefaults.cardColors(containerColor = if (selected) Color(0xFFEAF5D8) else Color(0xFFF7F5F0)), border = androidx.compose.foundation.BorderStroke(if (selected) 1.5.dp else 1.dp, if (selected) Color(0xFF79A83B) else Color(0xFFE5E2DA))) {
                                        Row(Modifier.fillMaxWidth().padding(12.dp), verticalAlignment = Alignment.CenterVertically) {
                                            RadioButton(selected, { domain = value }); Spacer(Modifier.width(4.dp))
                                            Text(label, style = MaterialTheme.typography.bodySmall, fontWeight = if (selected) FontWeight.SemiBold else FontWeight.Normal)
                                        }
                                    }
                                }
                            }
                        }
                    }
                    Text("Required records", style = MaterialTheme.typography.labelLarge, fontWeight = FontWeight.Medium)
                    OutlinedTextField(count, { count = it.filter(Char::isDigit).take(7) }, Modifier.fillMaxWidth(), singleLine = true, placeholder = { Text("50000") }, supportingText = { Text("Enter between 1 and 5,000,000 records") })
                    Text("Natural-language requirements", style = MaterialTheme.typography.labelLarge, fontWeight = FontWeight.Medium)
                    OutlinedTextField(requirements, { requirements = it.take(5000) }, Modifier.fillMaxWidth(), minLines = 5, placeholder = { Text("Describe required labels, features, class balance, quality constraints, and exclusions…") }, supportingText = { Text("${requirements.length}/5000 characters · Features and labels are inferred automatically") })
                    Text("Generation strategy", style = MaterialTheme.typography.labelLarge, fontWeight = FontWeight.Medium)
                    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                        strategies.forEach { (value, label, description) ->
                            val selected = strategy == value
                            Card(Modifier.fillMaxWidth().clickable { strategy = value }, colors = CardDefaults.cardColors(containerColor = if (selected) Color(0xFFEAF5D8) else Color(0xFFF7F5F0)), border = androidx.compose.foundation.BorderStroke(if (selected) 1.5.dp else 1.dp, if (selected) Color(0xFF79A83B) else Color(0xFFE5E2DA))) {
                                Row(Modifier.padding(12.dp), verticalAlignment = Alignment.CenterVertically) {
                                    RadioButton(selected, { strategy = value })
                                    Column(Modifier.weight(1f)) {
                                        Text(label + if (value == "adaptive") " · Recommended" else "", fontWeight = FontWeight.SemiBold, style = MaterialTheme.typography.bodyMedium)
                                        Text(description, color = forgeMuted, style = MaterialTheme.typography.bodySmall)
                                    }
                                }
                            }
                        }
                    }
                    Text("Output format", style = MaterialTheme.typography.labelLarge, fontWeight = FontWeight.Medium)
                    Row(horizontalArrangement = Arrangement.spacedBy(6.dp), modifier = Modifier.fillMaxWidth()) {
                        listOf("csv", "json", "jsonl", "parquet", "xlsx").forEach { f ->
                            FilterChip(selected = format == f, onClick = { format = f }, label = { Text(f.uppercase()) })
                        }
                    }
                    Button(enabled = !loading && !saving && projectId != null && count.toLongOrNull()?.let { it in 1..5000000 } == true && requirements.trim().length >= 3,
                        onClick = {
                            scope.launch {
                                saving = true; error = null
                                try {
                                    created = repository.createRequest(DatasetRequestCreate(project_id = projectId!!, requirements = requirements.trim(), domain = domain, record_count = count.toLong(), output_format = format, strategy = strategy.takeUnless { it == "adaptive" }))
                                } catch (e: Exception) { error = e.message ?: "Could not create dataset request" }
                                finally { saving = false }
                            }
                        }, modifier = Modifier.fillMaxWidth().height(48.dp), colors = ButtonDefaults.buttonColors(containerColor = forgeInk), shape = RoundedCornerShape(9.dp)) {
                        Icon(Icons.Default.AutoAwesome, null, tint = Color.White); Spacer(Modifier.width(8.dp)); Text(if (saving) "Submitting…" else "Create dataset request", color = Color.White)
                    }
                }
            }
        }
        item {
            Card(Modifier.fillMaxWidth().padding(horizontal = 16.dp), colors = CardDefaults.cardColors(containerColor = Color(0xFFFFFEFB)), border = androidx.compose.foundation.BorderStroke(1.dp, Color(0xFFE5E2DA))) {
                Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(7.dp)) {
                    Text("Requirement understanding", fontWeight = FontWeight.SemiBold)
                    Text("Describe the dataset in plain language. DataForge's requirement parser extracts relevant features and labels automatically.", color = forgeMuted, style = MaterialTheme.typography.bodySmall)
                    Text("A request is saved to your DataForge workspace. You can start its pipeline and monitor recorded stages.", color = forgeMuted, style = MaterialTheme.typography.bodySmall)
                }
            }
        }
    }
}

@Composable
private fun ForgeRequests(repository: DataForgeRepository, createOnly: Boolean, onError: (String) -> Unit) {
    val scope = rememberCoroutineScope()
    val context = LocalContext.current
    val prefs = remember { context.getSharedPreferences("dataforge_workspace_preferences", android.content.Context.MODE_PRIVATE) }
    var projects by remember { mutableStateOf<List<Project>>(emptyList()) }
    var requests by remember { mutableStateOf<List<DatasetRequest>>(emptyList()) }
    var projectId by remember { mutableStateOf<Int?>(null) }
    var requirements by remember { mutableStateOf("") }
    var domain by remember { mutableStateOf("phishing") }
    var count by remember { mutableStateOf("50000") }
    var format by remember { mutableStateOf(prefs.getString("default_format", "csv") ?: "csv") }
    var strategy by remember { mutableStateOf(prefs.getString("default_strategy", "adaptive") ?: "adaptive") }
    var confirmRunDialog by remember { mutableStateOf<DatasetRequest?>(null) }
    var loading by remember { mutableStateOf(true) }
    var selectedStages by remember { mutableStateOf<Pair<Int, List<PipelineStage>>?>(null) }
    var loadingStagesFor by remember { mutableStateOf<Int?>(null) }
    suspend fun load() { try { projects=repository.projects(); requests=repository.requests() } catch(e:Exception){onError(e.message ?: "Request load failed")} finally {loading=false} }
    LaunchedEffect(Unit) { load() }
    LazyColumn(contentPadding = PaddingValues(bottom = 20.dp)) {
        item { ForgePageHeader(if(createOnly) "Create dataset" else "Requests & pipelines", if(createOnly) "Describe the dataset you want DataForge to build" else "Submit requirements, run and monitor real pipeline jobs") }
        item {
            Card(Modifier.fillMaxWidth().padding(horizontal = 16.dp), colors = CardDefaults.cardColors(containerColor = Color(0xFFFFFEFB))) {
                Column(Modifier.padding(14.dp)) {
                    Text("Dataset requirements", fontWeight = FontWeight.SemiBold)
                    projects.forEach { p -> Row(verticalAlignment = Alignment.CenterVertically) { RadioButton(projectId==p.id,{projectId=p.id}); Text(p.name) } }
                    if(projects.isEmpty()) Text("Create a project before submitting a request.", color = forgeMuted)
                    OutlinedTextField(requirements,{requirements=it},Modifier.fillMaxWidth(),label={Text("Describe your dataset")},minLines=3)
                    OutlinedTextField(domain,{domain=it},Modifier.fillMaxWidth(),label={Text("Domain (phishing, attack_logs, vulnerable_code, user_behavior)")},singleLine=true)
                    OutlinedTextField(count,{count=it},Modifier.fillMaxWidth(),label={Text("Number of records")},singleLine=true)
                    Text("Generation strategy", fontWeight = FontWeight.SemiBold)
                    listOf("adaptive" to "Adaptive", "real_only" to "Real data only", "synthetic_only" to "Synthetic only", "real_plus_synthetic" to "Mixed data").forEach { option -> Row(verticalAlignment = Alignment.CenterVertically) { RadioButton(strategy == option.first, { strategy = option.first }); Text(option.second) } }
                    Text("Output format", fontWeight = FontWeight.SemiBold)
                    Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) { listOf("csv", "json", "jsonl", "parquet", "xlsx").forEach { option -> FilterChip(selected = format == option, onClick = { format = option }, label = { Text(option.uppercase()) }) } }
                    Button(enabled=projectId!=null && requirements.isNotBlank() && count.toLongOrNull()?.let{it in 1..5000000}==true && domain in listOf("phishing","attack_logs","vulnerable_code","user_behavior"),
                        onClick={scope.launch { try { repository.createRequest(DatasetRequestCreate(project_id=projectId!!,requirements=requirements.trim(),domain=domain,record_count=count.toLong(),output_format=format,strategy=strategy.takeUnless { it == "adaptive" })); requirements=""; load() } catch(e:Exception){onError(e.message ?: "Request submission failed")} } },
                        colors=ButtonDefaults.buttonColors(containerColor=forgeInk)) { Text("Submit request",color=Color.White) }
                }
            }
        }
        if(loading) item { LinearProgressIndicator(Modifier.fillMaxWidth().padding(16.dp)) }
        if(!createOnly) items(requests,key={it.id}) { req ->
            Card(Modifier.fillMaxWidth().padding(horizontal=16.dp,vertical=5.dp),colors=CardDefaults.cardColors(containerColor=Color(0xFFFFFEFB))) {
                Column(Modifier.padding(14.dp)) {
                    Text("Request #${req.id}",fontWeight=FontWeight.SemiBold)
                    Text(req.requirements,color=forgeMuted,maxLines=3)
                    Text("${req.domain} • ${req.record_count} records • ${req.status}",style=MaterialTheme.typography.labelSmall)
                    Row {
                        TextButton(enabled=req.status=="pending",onClick={ if (prefs.getBoolean("confirm_before_run", true)) confirmRunDialog = req else scope.launch { try { repository.runRequest(req.id); load() } catch(e:Exception){onError(e.message ?: "Run failed")} } }){Text("Run pipeline")}
                        TextButton(enabled=req.status=="pending"||req.status=="processing",onClick={scope.launch{try{repository.cancelRequest(req.id);load()}catch(e:Exception){onError(e.message ?: "Cancel failed")}}}){Text("Cancel")}
                        TextButton(enabled=loadingStagesFor != req.id,onClick={scope.launch{loadingStagesFor=req.id;try{selectedStages=req.id to repository.requestStages(req.id)}catch(e:Exception){onError(e.message ?: "Stage lookup failed")}finally{loadingStagesFor=null}}}){Text(if(loadingStagesFor==req.id) "Loading…" else "Stages")}
                    }
                }
            }
        }
    }
    confirmRunDialog?.let { req -> AlertDialog(onDismissRequest = { confirmRunDialog = null }, title = { Text("Start dataset pipeline?") }, text = { Text("This will begin processing Request #" + req.id + ".") }, confirmButton = { TextButton(onClick = { confirmRunDialog = null; scope.launch { try { repository.runRequest(req.id); load() } catch (e: Exception) { onError(e.message ?: "Run failed") } } }) { Text("Start pipeline") } }, dismissButton = { TextButton(onClick = { confirmRunDialog = null }) { Text("Cancel") } }) }
    selectedStages?.let { (requestId, stages) ->
        AlertDialog(
            onDismissRequest = { selectedStages = null },
            title = { Text("Pipeline stages · Request #$requestId") },
            text = {
                if (stages.isEmpty()) Text("The backend has not returned any pipeline stages for this request.")
                else Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    stages.forEachIndexed { index, stage ->
                        Row(verticalAlignment = Alignment.Top) {
                            Surface(color = when(stage.status?.lowercase()) {
                                "completed", "success", "passed" -> Color(0xFFE6F3D8)
                                "failed", "error" -> Color(0xFFFFE7E2)
                                "processing", "running" -> Color(0xFFE8F0FE)
                                else -> Color(0xFFF0EEE8)
                            }, shape = RoundedCornerShape(18.dp)) { Text("${index + 1}", Modifier.padding(horizontal = 9.dp, vertical = 4.dp), color = forgeInk) }
                            Spacer(Modifier.width(10.dp))
                            Column(Modifier.weight(1f)) {
                                Text(stage.name ?: stage.stage ?: "Stage ${index + 1}", fontWeight = FontWeight.SemiBold)
                                Text((stage.status ?: "status unavailable").replace('_', ' '), color = forgeMuted, style = MaterialTheme.typography.bodySmall)
                                stage.message?.takeIf { it.isNotBlank() }?.let { Text(it, style = MaterialTheme.typography.bodySmall) }
                            }
                        }
                    }
                }
            },
            confirmButton = { TextButton(onClick = { selectedStages = null }) { Text("Close") } }
        )
    }
}

@Composable
private fun ForgeDiscovery(repository: DataForgeRepository, onError: (String) -> Unit) {
    var search by remember { mutableStateOf("") }
    var domain by remember { mutableStateOf("") }
    var sources by remember { mutableStateOf<List<DiscoverySource>>(emptyList()) }
    var loading by remember { mutableStateOf(false) }
    LaunchedEffect(search,domain) {
        loading=true
        try { sources=repository.discovery(domain.ifBlank{null},search.ifBlank{null}) } catch(e:Exception){onError(e.message ?: "Discovery failed")}
        loading=false
    }
    LazyColumn(contentPadding=PaddingValues(bottom=20.dp)) {
        item { ForgePageHeader("Data discovery","Find registered public and API data sources") }
        item {
            Column(Modifier.padding(horizontal=16.dp)) {
                OutlinedTextField(search,{search=it},Modifier.fillMaxWidth(),label={Text("Search sources")},singleLine=true)
                OutlinedTextField(domain,{domain=it},Modifier.fillMaxWidth(),label={Text("Filter by domain")},singleLine=true)
            }
        }
        if(loading) item { LinearProgressIndicator(Modifier.fillMaxWidth().padding(16.dp)) }
        if(sources.isEmpty()&&!loading) item { ForgeEmpty("No matching sources returned by the discovery service.") }
        items(sources,key={it.id}) { source ->
            ForgeRecordCard(source.name,source.platform+" • "+source.domain,"License: ${source.license_status}",source.license_status)
            Text(source.source_url,Modifier.padding(horizontal=22.dp),style=MaterialTheme.typography.bodySmall,color=Color(0xFF527D22))
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun ForgeDatasets(
    repository: DataForgeRepository,
    onOpenDataset: (Dataset) -> Unit,
    onError: (String) -> Unit
) {
    var datasets by remember { mutableStateOf<List<Dataset>>(emptyList()) }
    var projects by remember { mutableStateOf<List<Project>>(emptyList()) }
    var loading by remember { mutableStateOf(true) }
    var search by remember { mutableStateOf("") }
    var domainFilter by remember { mutableStateOf("") }
    var statusFilter by remember { mutableStateOf("") }
    var sourceFilter by remember { mutableStateOf("") }
    var projectFilter by remember { mutableStateOf("") }
    var reload by remember { mutableIntStateOf(0) }

    LaunchedEffect(reload) {
        loading = true
        try {
            val loadedDatasets = repository.datasets()
            val loadedProjects = repository.projects()
            datasets = loadedDatasets
            projects = loadedProjects
        } catch (e: Exception) {
            onError(e.message ?: "Dataset load failed")
        } finally { loading = false }
    }

    val projectNames = projects.associate { it.id.toString() to it.name }
    val domains = datasets.map { it.domain }.distinct().sorted()
    val statuses = datasets.map { it.quality_status }.distinct().sorted()
    val sources = datasets.map { it.source_type }.distinct().sorted()
    val filtered = datasets.filter { ds ->
        val term = search.trim()
        (term.isBlank() || listOf(ds.name, ds.domain, ds.dataset_code.orEmpty(), ds.quality_status, ds.source_type, projectNames[ds.project_id.toString()].orEmpty()).any { it.contains(term, true) }) &&
        (domainFilter.isBlank() || ds.domain == domainFilter) &&
        (statusFilter.isBlank() || ds.quality_status == statusFilter) &&
        (sourceFilter.isBlank() || ds.source_type == sourceFilter) &&
        (projectFilter.isBlank() || ds.project_id.toString() == projectFilter)
    }
    val hasFilters = search.isNotBlank() || domainFilter.isNotBlank() || statusFilter.isNotBlank() || sourceFilter.isNotBlank() || projectFilter.isNotBlank()

    LazyColumn(contentPadding = PaddingValues(bottom = 24.dp)) {
        item { ForgePageHeader("Datasets", "Browse, search and manage datasets stored in your DataForge workspace") }
        item {
            Card(Modifier.fillMaxWidth().padding(horizontal = 16.dp), colors = CardDefaults.cardColors(containerColor = Color(0xFFFFFEFB)), border = androidx.compose.foundation.BorderStroke(1.dp, Color(0xFFE5E2DA))) {
                Column(Modifier.padding(12.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    OutlinedTextField(search, { search = it }, Modifier.fillMaxWidth(), label = { Text("Search name, code, domain, project, status or source") }, leadingIcon = { Icon(Icons.Default.Search, null) }, singleLine = true)
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        ForgeDatasetFilter("Domain", domainFilter, listOf("" to "All domains") + domains.map { it to it.replace('_', ' ') }, { domainFilter = it }, Modifier.weight(1f))
                        ForgeDatasetFilter("Quality status", statusFilter, listOf("" to "All statuses") + statuses.map { it to it.replace('_', ' ') }, { statusFilter = it }, Modifier.weight(1f))
                    }
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        ForgeDatasetFilter("Source type", sourceFilter, listOf("" to "All source types") + sources.map { it to it.replace('_', ' ') }, { sourceFilter = it }, Modifier.weight(1f))
                        ForgeDatasetFilter("Project", projectFilter, listOf("" to "All projects") + projects.map { it.id.toString() to it.name }, { projectFilter = it }, Modifier.weight(1f))
                    }
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Text(if (loading) "Loading datasets…" else "${filtered.size} of ${datasets.size} datasets", color = forgeMuted, style = MaterialTheme.typography.labelSmall, modifier = Modifier.weight(1f))
                        if (hasFilters) TextButton(onClick = { search = ""; domainFilter = ""; statusFilter = ""; sourceFilter = ""; projectFilter = "" }) { Text("Clear filters") }
                        IconButton(onClick = { reload++ }) { Icon(Icons.Default.Refresh, "Refresh datasets") }
                    }
                }
            }
        }
        if (loading) item { LinearProgressIndicator(Modifier.fillMaxWidth().padding(horizontal = 18.dp)) }
        if (!loading && filtered.isEmpty()) item {
            ForgeEmpty(if (datasets.isEmpty()) "No datasets yet. Datasets created by completed requests will appear here." else "No matching datasets. Try another search or clear the filters.")
        }
        items(filtered, key = { it.id }) { ds ->
            Card(
                Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 6.dp).clickable { onOpenDataset(ds) },
                colors = CardDefaults.cardColors(containerColor = Color(0xFFFFFEFB)),
                border = androidx.compose.foundation.BorderStroke(1.dp, Color(0xFFE5E2DA)),
                shape = RoundedCornerShape(12.dp)
            ) {
                Column(Modifier.padding(15.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Text(ds.dataset_code ?: "Dataset #${ds.id}", color = forgeMuted, style = MaterialTheme.typography.labelSmall, modifier = Modifier.weight(1f))
                        Surface(color = if (ds.quality_status == "validated") Color(0xFFE6F3D8) else Color(0xFFF0EEE8), shape = RoundedCornerShape(20.dp)) {
                            Text(ds.quality_status.replace('_', ' '), Modifier.padding(horizontal = 9.dp, vertical = 4.dp), style = MaterialTheme.typography.labelSmall, color = forgeInk)
                        }
                    }
                    Text(ds.name, fontWeight = FontWeight.SemiBold, style = MaterialTheme.typography.titleMedium, color = forgeInk)
                    Text(ds.domain.replace('_', ' '), color = forgeMuted, style = MaterialTheme.typography.bodySmall)
                    Text("Project: ${projectNames[ds.project_id.toString()] ?: "#${ds.project_id}"}", color = forgeMuted, style = MaterialTheme.typography.labelSmall)
                    HorizontalDivider(color = Color(0xFFE7E5DF))
                    Row(horizontalArrangement = Arrangement.spacedBy(18.dp)) {
                        Column { Text("Records", color = forgeMuted, style = MaterialTheme.typography.labelSmall); Text("%,d".format(ds.record_count), fontWeight = FontWeight.Medium) }
                        Column { Text("Source type", color = forgeMuted, style = MaterialTheme.typography.labelSmall); Text(ds.source_type.replace('_', ' '), fontWeight = FontWeight.Medium) }
                        Column { Text("Format", color = forgeMuted, style = MaterialTheme.typography.labelSmall); Text(ds.file_format.uppercase(), fontWeight = FontWeight.Medium) }
                    }
                    Text("View dataset details  →", color = Color(0xFF527D22), style = MaterialTheme.typography.labelMedium)
                }
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun ForgeDatasetFilter(
    label: String,
    selected: String,
    options: List<Pair<String, String>>,
    onSelected: (String) -> Unit,
    modifier: Modifier = Modifier
) {
    var expanded by remember { mutableStateOf(false) }
    ExposedDropdownMenuBox(expanded = expanded, onExpandedChange = { expanded = !expanded }, modifier = modifier) {
        OutlinedTextField(
            value = options.firstOrNull { it.first == selected }?.second ?: label,
            onValueChange = {},
            readOnly = true,
            singleLine = true,
            label = { Text(label, maxLines = 1) },
            trailingIcon = { ExposedDropdownMenuDefaults.TrailingIcon(expanded) },
            modifier = Modifier.fillMaxWidth().menuAnchor()
        )
        ExposedDropdownMenu(expanded = expanded, onDismissRequest = { expanded = false }) {
            options.forEach { (value, title) ->
                DropdownMenuItem(text = { Text(title) }, onClick = { onSelected(value); expanded = false })
            }
        }
    }
}

@Composable
private fun ForgeDatasetDetail(
    repository: DataForgeRepository,
    datasetId: Int,
    onBack: () -> Unit,
    onError: (String) -> Unit
) {
    var dataset by remember { mutableStateOf<Dataset?>(null) }
    var lineage by remember { mutableStateOf<List<Lineage>>(emptyList()) }
    var exports by remember { mutableStateOf<List<DataExport>>(emptyList()) }
    var loading by remember { mutableStateOf(true) }
    var reload by remember { mutableIntStateOf(0) }
    LaunchedEffect(datasetId, reload) {
        loading = true
        try {
            dataset = repository.dataset(datasetId)
            lineage = repository.lineage(datasetId)
            exports = repository.exports(datasetId)
        } catch (e: Exception) { onError(e.message ?: "Unable to load dataset details") }
        finally { loading = false }
    }
    LazyColumn(contentPadding = PaddingValues(bottom = 24.dp)) {
        item {
            Row(Modifier.fillMaxWidth().padding(horizontal = 12.dp, vertical = 8.dp), verticalAlignment = Alignment.CenterVertically) {
                TextButton(onClick = onBack) { Icon(Icons.Default.ArrowBack, null); Text("Back to datasets") }
                Spacer(Modifier.weight(1f))
                IconButton(onClick = { reload++ }) { Icon(Icons.Default.Refresh, "Refresh dataset") }
            }
        }
        if (loading) item { LinearProgressIndicator(Modifier.fillMaxWidth().padding(horizontal = 18.dp)) }
        dataset?.let { ds ->
            item { ForgePageHeader(ds.name, "${ds.dataset_code ?: "Dataset #${ds.id}"} · ${ds.domain.replace('_', ' ')}") }
            item {
                Card(Modifier.fillMaxWidth().padding(horizontal = 16.dp), colors = CardDefaults.cardColors(containerColor = Color(0xFFFFFEFB)), border = androidx.compose.foundation.BorderStroke(1.dp, Color(0xFFE5E2DA))) {
                    Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                        Text("Dataset metadata", fontWeight = FontWeight.SemiBold, style = MaterialTheme.typography.titleMedium)
                        ForgeDatasetDetailRow("Record count", "%,d".format(ds.record_count))
                        ForgeDatasetDetailRow("Domain", ds.domain)
                        ForgeDatasetDetailRow("Dataset type", ds.dataset_type)
                        ForgeDatasetDetailRow("Source type", ds.source_type.replace('_', ' '))
                        ForgeDatasetDetailRow("Quality status", ds.quality_status)
                        ForgeDatasetDetailRow("Pipeline stage", ds.stage)
                        ForgeDatasetDetailRow("File format", ds.file_format.uppercase())
                        ForgeDatasetDetailRow("Project ID", ds.project_id.toString())
                        ForgeDatasetDetailRow("Request ID", ds.request_id?.toString() ?: "—")
                        ForgeDatasetDetailRow("Schema version", ds.schema_version)
                        ForgeDatasetDetailRow("Created", ds.created_at)
                        ForgeDatasetDetailRow("Storage location", ds.storage_uri ?: "—")
                        HorizontalDivider(color = Color(0xFFE7E5DF))
                        Text("Features", fontWeight = FontWeight.Medium)
                        Text(ds.features.joinToString().ifBlank { "No feature metadata recorded." }, color = forgeMuted, style = MaterialTheme.typography.bodySmall)
                    }
                }
            }
        }
        item { ForgeSectionTitle("Data provenance and lineage · ${lineage.size}") }
        if (!loading && lineage.isEmpty()) item { ForgeEmpty("No lineage records are available for this dataset.") }
        items(lineage, key = { it.id }) { item ->
            Card(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 5.dp), colors = CardDefaults.cardColors(containerColor = Color(0xFFFFFEFB)), border = androidx.compose.foundation.BorderStroke(1.dp, Color(0xFFE5E2DA))) {
                Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    Text("${item.source_type.replace('_', ' ')} data · Lineage #${item.id}", fontWeight = FontWeight.SemiBold)
                    ForgeDatasetDetailRow("Record partition", item.record_ref ?: "—")
                    ForgeDatasetDetailRow("Generation method", item.generation_method ?: "—")
                    ForgeDatasetDetailRow("Original source ID", item.original_source_id?.toString() ?: "—")
                    ForgeDatasetDetailRow("Recorded", item.created_at)
                    Text("Transformations: ${item.transformation_history.joinToString(" → ").ifBlank { "None recorded" }}", color = forgeMuted, style = MaterialTheme.typography.bodySmall)
                }
            }
        }
        item { ForgeSectionTitle("Export history · ${exports.size}") }
        if (!loading && exports.isEmpty()) item { ForgeEmpty("No export records exist for this dataset.") }
        items(exports, key = { "detail-export-${it.id}" }) { ex ->
            Card(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 4.dp), colors = CardDefaults.cardColors(containerColor = Color(0xFFFFFEFB))) {
                Row(Modifier.fillMaxWidth().padding(14.dp), verticalAlignment = Alignment.CenterVertically) {
                    Column(Modifier.weight(1f)) { Text("${ex.file_format.uppercase()} · Export #${ex.id}", fontWeight = FontWeight.Medium); Text(ex.export_location ?: "No file location recorded.", color = forgeMuted, style = MaterialTheme.typography.bodySmall) }
                    Text(ex.status.replace('_', ' '), color = forgeMuted, style = MaterialTheme.typography.labelSmall)
                }
            }
        }
    }
}

@Composable
private fun ForgeDatasetDetailRow(label: String, value: String) {
    Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.Top) {
        Text(label, Modifier.weight(0.42f), color = forgeMuted, style = MaterialTheme.typography.bodySmall)
        Text(value, Modifier.weight(0.58f), color = forgeInk, style = MaterialTheme.typography.bodySmall)
    }
}

@Composable
private fun ForgePipelines(repository: DataForgeRepository, onError: (String) -> Unit) {
    var requests by remember { mutableStateOf<List<DatasetRequest>>(emptyList()) }
    var stages by remember { mutableStateOf<Map<Int, List<PipelineStage>>>(emptyMap()) }
    var loading by remember { mutableStateOf(true) }
    var reload by remember { mutableIntStateOf(0) }
    LaunchedEffect(reload) {
        loading = true
        try {
            val rows = repository.requests()
            requests = rows
            stages = rows.associate { req -> req.id to repository.requestStages(req.id) }
        } catch (e: Exception) { onError(e.message ?: "Unable to load pipeline requests and stages") }
        finally { loading = false }
    }
    LazyColumn(contentPadding = PaddingValues(bottom = 24.dp)) {
        item { ForgePageHeader("Pipeline Monitoring", "Inspect real pipeline stages and status for each dataset request") }
        item { Row(Modifier.fillMaxWidth().padding(horizontal = 18.dp), horizontalArrangement = Arrangement.End) { TextButton(onClick = { reload++ }) { Icon(Icons.Default.Refresh, null); Text("Refresh") } } }
        if (loading) item { LinearProgressIndicator(Modifier.fillMaxWidth().padding(horizontal = 18.dp)) }
        if (!loading && requests.isEmpty()) item { ForgeEmpty("No pipeline requests. Create a dataset request to see its processing stages here.") }
        items(requests, key = { it.id }) { req ->
            Card(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 6.dp), colors = CardDefaults.cardColors(containerColor = Color(0xFFFFFEFB)), border = androidx.compose.foundation.BorderStroke(1.dp, Color(0xFFE5E2DA))) {
                Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Column(Modifier.weight(1f)) { Text("Request #" + req.id + " · " + req.domain, fontWeight = FontWeight.SemiBold); Text(req.record_count.toString() + " records · " + req.requirements, color = forgeMuted, style = MaterialTheme.typography.bodySmall, maxLines = 3) }
                        Surface(color = Color(0xFFECEAE3), shape = RoundedCornerShape(16.dp)) { Text(req.status, Modifier.padding(horizontal = 10.dp, vertical = 5.dp), style = MaterialTheme.typography.labelSmall) }
                    }
                    HorizontalDivider(color = Color(0xFFE7E5DF))
                    val rowStages = stages[req.id].orEmpty()
                    if (rowStages.isEmpty()) Text("No stages recorded yet.", color = forgeMuted, style = MaterialTheme.typography.bodySmall)
                    else rowStages.forEachIndexed { index, stage ->
                        Row(verticalAlignment = Alignment.Top) {
                            Surface(color = when (stage.status?.lowercase()) { "completed", "success", "passed" -> Color(0xFFE6F3D8); "failed", "error" -> Color(0xFFFFE7E2); "processing", "running" -> Color(0xFFE8F0FE); else -> Color(0xFFF0EEE8) }, shape = RoundedCornerShape(16.dp)) { Text((index + 1).toString(), Modifier.padding(horizontal = 9.dp, vertical = 4.dp), color = forgeInk) }
                            Spacer(Modifier.width(10.dp))
                            Column(Modifier.weight(1f)) { Text((stage.stage ?: stage.name ?: "Stage " + (index + 1)).replace('_', ' '), fontWeight = FontWeight.Medium); Text(stage.status ?: "Status unavailable", color = forgeMuted, style = MaterialTheme.typography.labelSmall); stage.message?.takeIf { it.isNotBlank() }?.let { Text(it, style = MaterialTheme.typography.bodySmall) } }
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun ForgeExports(repository: DataForgeRepository, onError: (String) -> Unit) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    var rows by remember { mutableStateOf<List<Pair<Dataset, List<DataExport>>>>(emptyList()) }
    var loading by remember { mutableStateOf(true) }
    var busy by remember { mutableStateOf<Int?>(null) }
    var error by remember { mutableStateOf<String?>(null) }
    var reload by remember { mutableIntStateOf(0) }
    var pendingDownloadNotification by remember { mutableStateOf<Pair<String, Int>?>(null) }

    fun postDownloadNotification(fileName: String, exportId: Int) {
        val manager = context.getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
        val channelId = "dataforge_downloads"
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            manager.createNotificationChannel(
                NotificationChannel(channelId, "Dataset downloads", NotificationManager.IMPORTANCE_DEFAULT)
            )
        }
        val builder = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            Notification.Builder(context, channelId)
        } else {
            Notification.Builder(context)
        }
        manager.notify(
            exportId,
            builder.setSmallIcon(android.R.drawable.stat_sys_download_done)
                .setContentTitle("Dataset downloaded")
                .setContentText("$fileName saved to Downloads/DataForge")
                .setAutoCancel(true)
                .build()
        )
    }

    val notificationPermissionLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.RequestPermission()
    ) { granted ->
        val pending = pendingDownloadNotification
        if (granted && pending != null) postDownloadNotification(pending.first, pending.second)
        pendingDownloadNotification = null
    }

    fun notifyDownloadCompleted(fileName: String, exportId: Int) {
        if (Build.VERSION.SDK_INT >= 33 &&
            context.checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED
        ) {
            pendingDownloadNotification = fileName to exportId
            notificationPermissionLauncher.launch(Manifest.permission.POST_NOTIFICATIONS)
        } else {
            postDownloadNotification(fileName, exportId)
        }
    }

    LaunchedEffect(reload) {
        loading = true; error = null
        try { val ds = repository.datasets(); rows = ds.map { it to repository.exports(it.id) } }
        catch (e: Exception) { error = e.message ?: "Unable to load exports" }
        finally { loading = false }
    }
    LazyColumn(contentPadding = PaddingValues(bottom = 24.dp)) {
        item { ForgePageHeader("Exports", "Create and review export records for validated datasets") }
        item { Row(Modifier.fillMaxWidth().padding(horizontal = 18.dp), horizontalArrangement = Arrangement.End) { TextButton(onClick = { reload++ }) { Icon(Icons.Default.Refresh, null); Text("Refresh") } } }
        error?.let { item { Text(it, Modifier.padding(horizontal = 18.dp), color = Color(0xFFB42318), style = MaterialTheme.typography.bodySmall) } }
        if (loading) item { LinearProgressIndicator(Modifier.fillMaxWidth().padding(horizontal = 18.dp)) }
        if (!loading && rows.isEmpty()) item { ForgeEmpty("No datasets available. Create a dataset before requesting an export.") }
        items(rows, key = { it.first.id }) { (dataset, exports) ->
            Card(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 6.dp), colors = CardDefaults.cardColors(containerColor = Color(0xFFFFFEFB)), border = androidx.compose.foundation.BorderStroke(1.dp, Color(0xFFE5E2DA))) {
                Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text(dataset.name, fontWeight = FontWeight.SemiBold)
                    Text((dataset.dataset_code ?: "Dataset #" + dataset.id) + " · " + dataset.quality_status, color = forgeMuted, style = MaterialTheme.typography.labelSmall)
                    Row(horizontalArrangement = Arrangement.spacedBy(4.dp), modifier = Modifier.fillMaxWidth()) { listOf("csv", "json", "jsonl", "parquet", "xlsx").forEach { format -> FilterChip(selected = false, enabled = busy != dataset.id && dataset.quality_status == "validated", onClick = { scope.launch { busy = dataset.id; error = null; try { repository.createExport(dataset.id, format); reload++ } catch (e: Exception) { error = e.message ?: "Export creation failed" } finally { busy = null } } }, label = { Text(format.uppercase()) }) } }
                    if (exports.isEmpty()) Text("No exports requested for this dataset.", color = forgeMuted, style = MaterialTheme.typography.bodySmall)
                    exports.forEach { ex ->
                        HorizontalDivider(color = Color(0xFFE7E5DF))
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            Column(Modifier.weight(1f)) { Text(ex.file_format.uppercase() + " · Export #" + ex.id, fontWeight = FontWeight.Medium, style = MaterialTheme.typography.bodySmall); Text(ex.status + (ex.error_message?.let { " · " + it } ?: ""), color = forgeMuted, style = MaterialTheme.typography.labelSmall) }
                            if (ex.status == "completed") TextButton(enabled = busy != ex.id, onClick = { scope.launch { busy = ex.id; error = null; try {
                                val body = repository.downloadExport(ex.id)
                                val fileName = "dataforge-export-" + ex.id + "." + ex.file_format
                                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                                    val values = ContentValues().apply { put(MediaStore.Downloads.DISPLAY_NAME, fileName); put(MediaStore.Downloads.MIME_TYPE, when (ex.file_format) { "json" -> "application/json"; "jsonl" -> "application/x-ndjson"; "parquet" -> "application/octet-stream"; "xlsx" -> "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"; else -> "text/csv" }); put(MediaStore.Downloads.RELATIVE_PATH, Environment.DIRECTORY_DOWNLOADS + "/DataForge"); put(MediaStore.Downloads.IS_PENDING, 1) }
                                    val uri = context.contentResolver.insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, values) ?: throw IllegalStateException("Could not create a Downloads file")
                                    context.contentResolver.openOutputStream(uri).use { output -> if (output == null) throw IllegalStateException("Could not open Downloads file"); body.byteStream().use { input -> input.copyTo(output) } }
                                    val done = ContentValues().apply { put(MediaStore.Downloads.IS_PENDING, 0) }; context.contentResolver.update(uri, done, null, null)
                                } else { val dir = File(context.getExternalFilesDir(Environment.DIRECTORY_DOWNLOADS), "DataForge"); dir.mkdirs(); FileOutputStream(File(dir, fileName)).use { output -> body.byteStream().use { input -> input.copyTo(output) } } }
                                error = "Saved " + fileName + " to Downloads/DataForge"
                                notifyDownloadCompleted(fileName, ex.id)
                            } catch (e: Exception) { error = e.message ?: "Download failed" } finally { busy = null } } }) { Text("Download") }
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun ForgeQualityReports(repository: DataForgeRepository, onError: (String) -> Unit) {
    var datasets by remember { mutableStateOf<List<Dataset>>(emptyList()) }
    var reports by remember { mutableStateOf<Map<Int, QualityReport?>>(emptyMap()) }
    var reportErrors by remember { mutableStateOf<Map<Int, String>>(emptyMap()) }
    var expandedReportId by remember { mutableStateOf<Int?>(null) }
    var loading by remember { mutableStateOf(true) }
    var reload by remember { mutableIntStateOf(0) }
    LaunchedEffect(reload) {
        loading = true
        try {
            datasets = repository.datasets()
            val result = datasets.map { ds -> ds.id to runCatching { repository.quality(ds.id) } }
            reports = result.mapNotNull { (id, value) -> value.getOrNull()?.let { id to it } }.toMap()
            reportErrors = result.mapNotNull { (id, value) -> value.exceptionOrNull()?.let { id to (it.message ?: "Report unavailable") } }.toMap()
        } catch (e: Exception) { onError(e.message ?: "Unable to load quality reports") }
        finally { loading = false }
    }
    LazyColumn(contentPadding = PaddingValues(bottom = 24.dp)) {
        item { ForgePageHeader("Quality Reports", "Review quality metrics returned by the backend for each dataset") }
        item { Row(Modifier.fillMaxWidth().padding(horizontal = 18.dp), horizontalArrangement = Arrangement.End) { TextButton(onClick = { reload++ }) { Icon(Icons.Default.Refresh, null); Text("Refresh") } } }
        if (loading) item { LinearProgressIndicator(Modifier.fillMaxWidth().padding(horizontal = 18.dp)) }
        if (!loading && datasets.isEmpty()) item { ForgeEmpty("No datasets available for quality reporting.") }
        items(datasets, key = { it.id }) { ds ->
            val report = reports[ds.id]
            val unavailable = reportErrors[ds.id]
            val isDemo = report?.validation_results?.get("mock") == true
            val expanded = expandedReportId == ds.id
            Card(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 6.dp), colors = CardDefaults.cardColors(containerColor = Color(0xFFFFFEFB)), border = androidx.compose.foundation.BorderStroke(1.dp, Color(0xFFE5E2DA))) {
                Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Row(verticalAlignment = Alignment.CenterVertically) { Column(Modifier.weight(1f)) { Text(ds.name, fontWeight = FontWeight.SemiBold); Text("Dataset #" + ds.id + " · " + ds.quality_status, color = forgeMuted, style = MaterialTheme.typography.labelSmall) }; Text(if (report == null) "Unavailable" else if (isDemo) "Demo metrics" else "Report available", color = if (report == null) Color(0xFFB45A36) else Color(0xFF0F805C), style = MaterialTheme.typography.labelSmall) }
                    if (report != null) {
                        listOf("Completeness" to report.completeness_score, "Validity" to report.validity_score, "Uniqueness" to report.uniqueness_score, "Consistency" to report.consistency_score).forEach { metric ->
                            Row(verticalAlignment = Alignment.CenterVertically) { Text(metric.first, Modifier.width(110.dp), style = MaterialTheme.typography.bodySmall, color = forgeMuted); val score = metric.second; Text(if (score == null) "Not reported" else "" + (score * 100).toInt() + "%", style = MaterialTheme.typography.labelMedium) }
                            LinearProgressIndicator(progress = { (metric.second ?: 0.0).toFloat().coerceIn(0f, 1f) }, modifier = Modifier.fillMaxWidth().height(5.dp), color = Color(0xFF0F9D6B), trackColor = Color(0xFFECEAE3))
                        }
                        if (isDemo) {
                            Text("These values are marked as demo metrics by the backend and are not verified measurements of this dataset.", color = Color(0xFF9A5B20), style = MaterialTheme.typography.bodySmall)
                        }
                        Text("Warnings: " + report.warnings.size, color = forgeMuted, style = MaterialTheme.typography.labelSmall)
                        report.warnings.forEach { warning -> Text("• " + warning.toString(), color = forgeMuted, style = MaterialTheme.typography.bodySmall) }
                        TextButton(onClick = { expandedReportId = if (expanded) null else ds.id }) { Text(if (expanded) "Hide report details" else "View report details") }
                        if (expanded) {
                            HorizontalDivider(color = Color(0xFFE7E5DF))
                            Text("Report ID: ${report.id}", style = MaterialTheme.typography.bodySmall)
                            Text("Generated: ${report.created_at}", style = MaterialTheme.typography.bodySmall)
                            report.report_location?.let { Text("Report location: $it", style = MaterialTheme.typography.bodySmall) }
                            report.validation_results.forEach { (key, value) ->
                                Text(key.replace('_', ' ') + ": " + (value?.toString() ?: "—"), color = forgeMuted, style = MaterialTheme.typography.bodySmall)
                            }
                        }
                    } else Text(unavailable ?: "No quality report has been generated for this dataset yet.", color = forgeMuted, style = MaterialTheme.typography.bodySmall)
                }
            }
        }
    }
}

@Composable
private fun ForgeDatasetIntelligence(repository: DataForgeRepository, onError: (String) -> Unit) {
    val scope = rememberCoroutineScope()
    var datasets by remember { mutableStateOf<List<Dataset>>(emptyList()) }
    var selectedId by remember { mutableStateOf<Int?>(null) }
    var leftId by remember { mutableStateOf<Int?>(null) }
    var rightId by remember { mutableStateOf<Int?>(null) }
    var profile by remember { mutableStateOf<Map<String, Any?>?>(null) }
    var comparison by remember { mutableStateOf<Map<String, Any?>?>(null) }
    var loading by remember { mutableStateOf(true) }
    var busy by remember { mutableStateOf(false) }
    LaunchedEffect(Unit) { try { datasets = repository.datasets(); selectedId = datasets.firstOrNull()?.id; leftId = datasets.firstOrNull()?.id; rightId = datasets.getOrNull(1)?.id } catch (e: Exception) { onError(e.message ?: "Unable to load datasets") } finally { loading = false } }
    LazyColumn(contentPadding = PaddingValues(bottom = 24.dp)) {
        item { ForgePageHeader("Dataset Intelligence", "Profile actual stored records and compare dataset versions") }
        if (loading) item { LinearProgressIndicator(Modifier.fillMaxWidth().padding(horizontal = 18.dp)) }
        item {
            Card(Modifier.fillMaxWidth().padding(horizontal = 16.dp), colors = CardDefaults.cardColors(containerColor = Color(0xFFFFFEFB))) {
                Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text("Dataset profiler and validation", fontWeight = FontWeight.SemiBold)
                    datasets.forEach { ds -> Row(verticalAlignment = Alignment.CenterVertically) { RadioButton(selectedId == ds.id, { selectedId = ds.id; profile = null }); Text(ds.name) } }
                    Button(enabled = selectedId != null && !busy, onClick = { busy = true; profile = null; scope.launch { try { profile = repository.profile(selectedId!!) } catch (e: Exception) { onError(e.message ?: "Profiling failed") } finally { busy = false } } }, colors = ButtonDefaults.buttonColors(containerColor = forgeInk)) { Text(if (busy) "Analyzing…" else "Analyze dataset", color = Color.White) }
                    profile?.let { result -> result.forEach { (key, value) -> Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) { Text(key.replace('_', ' '), color = forgeMuted, style = MaterialTheme.typography.bodySmall); Text(value?.toString() ?: "—", style = MaterialTheme.typography.bodySmall) } } }
                }
            }
        }
        item {
            Card(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 10.dp), colors = CardDefaults.cardColors(containerColor = Color(0xFFFFFEFB))) {
                Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text("Compare datasets", fontWeight = FontWeight.SemiBold)
                    Text("Choose two different datasets to compare their actual stored records.", color = forgeMuted, style = MaterialTheme.typography.bodySmall)
                    datasets.forEach { ds -> Row(verticalAlignment = Alignment.CenterVertically) { RadioButton(leftId == ds.id, { leftId = ds.id; comparison = null }); Text("A · " + ds.name) } }
                    datasets.forEach { ds -> Row(verticalAlignment = Alignment.CenterVertically) { RadioButton(rightId == ds.id, { rightId = ds.id; comparison = null }); Text("B · " + ds.name) } }
                    Button(enabled = leftId != null && rightId != null && leftId != rightId && !busy, onClick = { busy = true; comparison = null; scope.launch { try { comparison = repository.compare(leftId!!, rightId!!) } catch (e: Exception) { onError(e.message ?: "Comparison failed") } finally { busy = false } } }, colors = ButtonDefaults.buttonColors(containerColor = forgeInk)) { Text("Compare datasets", color = Color.White) }
                    comparison?.let { result -> result.forEach { (key, value) -> Column { Text(key.replace('_', ' '), fontWeight = FontWeight.Medium, style = MaterialTheme.typography.bodySmall); Text(value?.toString() ?: "—", color = forgeMuted, style = MaterialTheme.typography.bodySmall) } } }
                }
            }
        }
    }
}

@Composable
private fun ForgeGlobalSearch(
    repository: DataForgeRepository,
    query: String,
    onQueryChange: (String) -> Unit,
    onOpenProject: (Project) -> Unit,
    onOpenDataset: (Dataset) -> Unit,
    onError: (String) -> Unit
) {
    var projects by remember { mutableStateOf<List<Project>>(emptyList()) }
    var datasets by remember { mutableStateOf<List<Dataset>>(emptyList()) }
    var loading by remember { mutableStateOf(false) }
    LaunchedEffect(query) {
        val q = query.trim()
        if (q.isBlank()) {
            projects = emptyList()
            datasets = emptyList()
            loading = false
        } else {
            loading = true
            try {
                val (allProjects, allDatasets) = coroutineScope {
                    val projectResult = async { repository.projects() }
                    val datasetResult = async { repository.datasets() }
                    projectResult.await() to datasetResult.await()
                }
                projects = allProjects.filter { it.name.contains(q, true) || it.description.orEmpty().contains(q, true) || it.status.contains(q, true) }.take(10)
                datasets = allDatasets.filter { it.name.contains(q, true) || it.domain.contains(q, true) || it.dataset_code.orEmpty().contains(q, true) || it.quality_status.contains(q, true) || it.source_type.contains(q, true) }.take(10)
            } catch (e: Exception) {
                onError(e.message ?: "Search failed")
            } finally {
                loading = false
            }
        }
    }
    LazyColumn(contentPadding = PaddingValues(bottom = 24.dp)) {
        item { ForgePageHeader("Search", "Find projects and datasets in your DataForge workspace") }
        item {
            OutlinedTextField(
                value = query,
                onValueChange = onQueryChange,
                modifier = Modifier.fillMaxWidth().padding(horizontal = 16.dp),
                placeholder = { Text("Search datasets, projects…") },
                leadingIcon = { Icon(Icons.Default.Search, null) },
                singleLine = true
            )
        }
        if (loading) item { LinearProgressIndicator(Modifier.fillMaxWidth().padding(horizontal = 18.dp)) }
        item { ForgeSectionTitle("Projects · " + projects.size) }
        if (!loading && query.isNotBlank() && projects.isEmpty()) item { ForgeEmpty("No matching projects.") }
        items(projects, key = { "search-project-" + it.id }) { project ->
            Card(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 4.dp).clickable { onOpenProject(project) },
                colors = CardDefaults.cardColors(containerColor = Color(0xFFFFFEFB)),
                border = androidx.compose.foundation.BorderStroke(1.dp, Color(0xFFE5E2DA))) {
                Column(Modifier.padding(14.dp)) {
                    Text(project.name, fontWeight = FontWeight.SemiBold)
                    Text("Project · " + project.status + " · #" + project.id, color = forgeMuted, style = MaterialTheme.typography.bodySmall)
                }
            }
        }
        item { ForgeSectionTitle("Datasets · " + datasets.size) }
        if (!loading && query.isNotBlank() && datasets.isEmpty()) item { ForgeEmpty("No matching datasets.") }
        items(datasets, key = { "search-dataset-" + it.id }) { dataset ->
            Card(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 4.dp).clickable { onOpenDataset(dataset) },
                colors = CardDefaults.cardColors(containerColor = Color(0xFFFFFEFB)),
                border = androidx.compose.foundation.BorderStroke(1.dp, Color(0xFFE5E2DA))) {
                Column(Modifier.padding(14.dp)) {
                    Text(dataset.name, fontWeight = FontWeight.SemiBold)
                    Text("Dataset · " + dataset.domain.replace('_', ' ') + " · #" + dataset.id, color = forgeMuted, style = MaterialTheme.typography.bodySmall)
                }
            }
        }
        if (!loading && query.isBlank()) item { ForgeEmpty("Enter at least one character to search your projects and datasets.") }
    }
}

@Composable
private fun ForgeDataDictionary(repository: DataForgeRepository, onError: (String) -> Unit) {
    var datasets by remember { mutableStateOf<List<Dataset>>(emptyList()) }
    var loading by remember { mutableStateOf(true) }
    var query by remember { mutableStateOf("") }
    LaunchedEffect(Unit) { try { datasets = repository.datasets() } catch (e: Exception) { onError(e.message ?: "Could not load dataset schemas") } finally { loading = false } }
    val fields = datasets.flatMap { ds -> ds.features.map { feature -> Triple(feature, ds.name, ds.domain) } }.distinctBy { it.first.lowercase() }
        .filter { query.isBlank() || it.first.contains(query, true) || it.second.contains(query, true) || it.third.contains(query, true) }.sortedBy { it.first.lowercase() }
    LazyColumn(contentPadding = PaddingValues(bottom = 20.dp)) {
        item { ForgePageHeader("Data Dictionary", "Field names and schema features registered in your datasets") }
        item { OutlinedTextField(query, { query = it }, Modifier.fillMaxWidth().padding(horizontal = 16.dp), label = { Text("Search fields or datasets") }, singleLine = true) }
        if (loading) item { LinearProgressIndicator(Modifier.fillMaxWidth().padding(16.dp)) }
        item { ForgeSectionTitle("Registered fields · " + fields.size) }
        if (!loading && fields.isEmpty()) item { ForgeEmpty("No feature definitions are available from the current datasets. Create or select a dataset with registered features.") }
        items(fields, key = { it.first + "-" + it.second }) { field -> ForgeRecordCard(field.first, field.second, "Domain: " + field.third, "Schema field") }
        item { ForgeSectionTitle("Dataset schemas · " + datasets.size) }
        items(datasets, key = { "schema-" + it.id }) { ds -> ForgeRecordCard(ds.name, "Schema " + ds.schema_version, ds.features.joinToString().ifBlank { "No feature metadata returned" }, ds.stage) }
    }
}

@Composable
private fun ForgeFeedbackPage() {
    val context = LocalContext.current
    var category by remember { mutableStateOf("Bug report") }
    var message by remember { mutableStateOf("") }
    Column(Modifier.fillMaxSize().padding(18.dp)) {
        ForgePageHeader("Feedback", "Share feedback about your DataForge experience")
        Card(colors = CardDefaults.cardColors(containerColor = Color(0xFFFFFEFB))) {
            Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                Text("Feedback form", fontWeight = FontWeight.SemiBold)
                listOf("Bug report", "Feature request", "Usability", "Other").forEach { option -> Row(verticalAlignment = Alignment.CenterVertically) { RadioButton(selected = category == option, onClick = { category = option }); Text(option) } }
                OutlinedTextField(message, { message = it }, Modifier.fillMaxWidth(), label = { Text("Describe your feedback") }, minLines = 4)
                Text("The website hosts feedback through Google Forms. Your draft here is not submitted or stored.", color = forgeMuted, style = MaterialTheme.typography.bodySmall)
                Button(onClick = { context.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse("https://docs.google.com/forms/d/e/1FAIpQLSf47GTVNt98zaB6_qD5PeWjIhopeOakhqQdAHK4Ljj2Eq25EA/viewform"))) }, colors = ButtonDefaults.buttonColors(containerColor = forgeInk)) { Text("Open feedback form", color = Color.White) }
            }
        }
    }
}

@Composable
private fun ForgeInfoPage(title:String,subtitle:String,body:String){
    Column(Modifier.fillMaxSize().padding(18.dp)){
        ForgePageHeader(title,subtitle)
        Card(colors=CardDefaults.cardColors(containerColor=Color(0xFFFFFEFB))){
            Text(body,Modifier.padding(18.dp),style=MaterialTheme.typography.bodyMedium)
        }
    }
}

@Composable
private fun ForgeAccount(user: User, onSignOut: suspend () -> Unit) {
    val scope = rememberCoroutineScope()
    Column(Modifier.fillMaxSize().padding(18.dp)) {
        ForgePageHeader("Account", "Your signed-in DataForge identity")
        Card(colors = CardDefaults.cardColors(containerColor = Color(0xFFFFFEFB))) {
            Column(Modifier.fillMaxWidth().padding(18.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Box(Modifier.size(54.dp).background(forgeInk, RoundedCornerShape(50)), Alignment.Center) { Text(user.name.take(2).uppercase(), color = Color.White, fontWeight = FontWeight.Bold) }
                Text(user.name, style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.Bold)
                Text(user.email, color = forgeMuted)
                Text("Account ID: " + user.id, style = MaterialTheme.typography.labelSmall, color = forgeMuted)
                Text("Your account is managed through Google sign-in. Your Android and web workspace share the same DataForge account.", style = MaterialTheme.typography.bodySmall, color = forgeMuted)
                Spacer(Modifier.height(8.dp))
                Button(onClick = { scope.launch { onSignOut() } }, colors = ButtonDefaults.buttonColors(containerColor = forgeInk)) { Text("Sign out", color = Color.White) }
            }
        }
    }
}

@Composable
private fun ForgeSettings(user: User) {
    val context = LocalContext.current
    val prefs = remember { context.getSharedPreferences("dataforge_workspace_preferences", android.content.Context.MODE_PRIVATE) }
    var strategy by remember { mutableStateOf(prefs.getString("default_strategy", "adaptive") ?: "adaptive") }
    var format by remember { mutableStateOf(prefs.getString("default_format", "csv") ?: "csv") }
    var confirmRun by remember { mutableStateOf(prefs.getBoolean("confirm_before_run", true)) }
    Column(Modifier.fillMaxSize().padding(18.dp)) {
        ForgePageHeader("Settings", "Manage local workspace defaults")
        Card(colors = CardDefaults.cardColors(containerColor = Color(0xFFFFFEFB))) {
            Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Text("Account", fontWeight = FontWeight.SemiBold)
                Text(user.name, fontWeight = FontWeight.Medium)
                Text(user.email, color = forgeMuted, style = MaterialTheme.typography.bodySmall)
                Text("Your account is managed by the configured sign-in provider.", color = forgeMuted, style = MaterialTheme.typography.bodySmall)
            }
        }
        Spacer(Modifier.height(14.dp))
        Card(colors = CardDefaults.cardColors(containerColor = Color(0xFFFFFEFB))) {
            Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Text("Dataset creation defaults", fontWeight = FontWeight.SemiBold)
                Text("These preferences are stored on this device and preselect options for new requests.", color = forgeMuted, style = MaterialTheme.typography.bodySmall)
                Text("Default generation strategy", style = MaterialTheme.typography.labelLarge)
                listOf("adaptive" to "Adaptive", "real_only" to "Real data only", "synthetic_only" to "Synthetic only", "real_plus_synthetic" to "Mixed data").forEach { option -> Row(verticalAlignment = Alignment.CenterVertically) { RadioButton(strategy == option.first, { strategy = option.first; prefs.edit().putString("default_strategy", strategy).apply() }); Text(option.second) } }
                Text("Default output format", style = MaterialTheme.typography.labelLarge)
                listOf("csv", "json", "jsonl", "parquet", "xlsx").forEach { option -> Row(verticalAlignment = Alignment.CenterVertically) { RadioButton(format == option, { format = option; prefs.edit().putString("default_format", format).apply() }); Text(option.uppercase()) } }
            }
        }
        Spacer(Modifier.height(14.dp))
        Card(colors = CardDefaults.cardColors(containerColor = Color(0xFFFFFEFB))) {
            Row(Modifier.fillMaxWidth().padding(16.dp), verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f)) { Text("Pipeline safety", fontWeight = FontWeight.SemiBold); Text("Confirm before starting a pipeline", color = forgeMuted, style = MaterialTheme.typography.bodySmall) }
                Switch(checked = confirmRun, onCheckedChange = { confirmRun = it; prefs.edit().putBoolean("confirm_before_run", it).apply() })
            }
        }
        Spacer(Modifier.height(12.dp))
        Text("API connection", fontWeight = FontWeight.SemiBold)
        Text("Connected to the shared DataForge backend. Backend connection details are managed by deployment and cannot be edited here.", color = forgeMuted, style = MaterialTheme.typography.bodySmall)
    }
}
