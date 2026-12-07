package com.dataforge.android

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import com.dataforge.android.data.*
import kotlinx.coroutines.launch

private enum class Tab(val label: String) {
    HOME("Home"), PROJECTS("Projects"), REQUESTS("Requests"),
    DISCOVERY("Discovery"), DATASETS("Datasets"), ACCOUNT("Account")
}

@Composable
fun WorkspaceScreen(repository: DataForgeRepository, user: User, onSignOut: suspend () -> Unit) {
    var tab by remember { mutableStateOf(Tab.HOME) }
    var error by remember { mutableStateOf<String?>(null) }
    val scope = rememberCoroutineScope()
    Scaffold(bottomBar = {
        NavigationBar {
            Tab.entries.forEach { item ->
                val icon = when (item) {
                    Tab.HOME -> Icons.Default.Dashboard
                    Tab.PROJECTS -> Icons.Default.Folder
                    Tab.REQUESTS -> Icons.Default.Send
                    Tab.DISCOVERY -> Icons.Default.Search
                    Tab.DATASETS -> Icons.Default.Storage
                    Tab.ACCOUNT -> Icons.Default.AccountCircle
                }
                NavigationBarItem(selected = tab == item, onClick = { tab = item; error = null },
                    icon = { Icon(icon, contentDescription = item.label) }, label = { Text(item.label) })
            }
        }
    }) { padding ->
        Column(Modifier.fillMaxSize().padding(padding)) {
            error?.let { Text(it, Modifier.padding(12.dp), color = MaterialTheme.colorScheme.error) }
            when (tab) {
                Tab.HOME -> DashboardPage(repository)
                Tab.PROJECTS -> ProjectsPage(repository) { error = it }
                Tab.REQUESTS -> RequestsPage(repository) { error = it }
                Tab.DISCOVERY -> DiscoveryPage(repository)
                Tab.DATASETS -> DatasetsPage(repository) { error = it }
                Tab.ACCOUNT -> Column(Modifier.padding(20.dp)) {
                    Text("Account", style = MaterialTheme.typography.headlineMedium)
                    Text(user.name, style = MaterialTheme.typography.titleLarge)
                    Text(user.email)
                    Text("User ID: " + user.id)
                    Spacer(Modifier.height(16.dp))
                    OutlinedButton(onClick = { scope.launch { onSignOut() } }) { Text("Sign out") }
                }
            }
        }
    }
}

@Composable
private fun Heading(title: String, subtitle: String) {
    Column(Modifier.padding(16.dp)) {
        Text(title, style = MaterialTheme.typography.headlineMedium, fontWeight = FontWeight.Bold)
        Text(subtitle, style = MaterialTheme.typography.bodySmall)
    }
}

@Composable
private fun DashboardPage(repository: DataForgeRepository) {
    var stats by remember { mutableStateOf<DashboardStats?>(null) }
    var error by remember { mutableStateOf<String?>(null) }
    LaunchedEffect(Unit) {
        try { stats = repository.dashboard() } catch (e: Exception) { error = e.message }
    }
    LazyColumn {
        item { Heading("Dashboard", "Live statistics from your DataForge account") }
        error?.let { item { Text(it, Modifier.padding(16.dp), color = MaterialTheme.colorScheme.error) } }
        stats?.let { s ->
            item { StatCard("Projects", s.projects.values.sum()) }
            item { StatCard("Requests", s.requests.values.sum()) }
            item { StatCard("Datasets", s.datasets.values.sum()) }
            item { StatCard("Dataset records", s.total_dataset_records) }
            item { StatCard("Exports", s.exports) }
        }
        if (stats == null && error == null) item { LinearProgressIndicator(Modifier.fillMaxWidth()) }
    }
}

@Composable
private fun StatCard(label: String, value: Number) {
    ElevatedCard(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 5.dp)) {
        Row(Modifier.fillMaxWidth().padding(16.dp), horizontalArrangement = Arrangement.SpaceBetween) {
            Text(label)
            Text(value.toString(), fontWeight = FontWeight.Bold)
        }
    }
}

@Composable
private fun ProjectsPage(repository: DataForgeRepository, onError: (String) -> Unit) {
    val scope = rememberCoroutineScope()
    var projects by remember { mutableStateOf<List<Project>>(emptyList()) }
    var name by remember { mutableStateOf("") }
    var description by remember { mutableStateOf("") }
    var busy by remember { mutableStateOf(true) }
    suspend fun reload() {
        busy = true
        try { projects = repository.projects() } catch (e: Exception) { onError(e.message ?: "Project load failed") }
        finally { busy = false }
    }
    LaunchedEffect(Unit) { reload() }
    LazyColumn {
        item { Heading("Projects", "Create, archive and delete workspaces") }
        item {
            Column(Modifier.padding(horizontal = 16.dp)) {
                OutlinedTextField(name, { name = it }, label = { Text("Project name") },
                    modifier = Modifier.fillMaxWidth(), singleLine = true)
                OutlinedTextField(description, { description = it }, label = { Text("Description (optional)") },
                    modifier = Modifier.fillMaxWidth())
                Button(enabled = name.isNotBlank(), onClick = {
                    scope.launch {
                        try { repository.createProject(name, description); name = ""; description = ""; reload() }
                        catch (e: Exception) { onError(e.message ?: "Create project failed") }
                    }
                }) { Text("Create project") }
            }
        }
        if (busy) item { LinearProgressIndicator(Modifier.fillMaxWidth()) }
        items(projects, key = { it.id }) { project ->
            ElevatedCard(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 5.dp)) {
                Column(Modifier.padding(12.dp)) {
                    Text(project.name, fontWeight = FontWeight.SemiBold)
                    Text(project.description ?: "No description")
                    Text("ID " + project.id + " • " + project.status)
                    Row {
                        TextButton(onClick = {
                            scope.launch {
                                try {
                                    val next = if (project.status == "active") "archived" else "active"
                                    repository.updateProject(project.id, project.name, project.description, next)
                                    reload()
                                } catch (e: Exception) { onError(e.message ?: "Update failed") }
                            }
                        }) { Text(if (project.status == "active") "Archive" else "Activate") }
                        TextButton(onClick = {
                            scope.launch {
                                try { repository.deleteProject(project.id); reload() }
                                catch (e: Exception) { onError(e.message ?: "Delete failed") }
                            }
                        }) { Text("Delete") }
                    }
                }
            }
        }
    }
}

@Composable
private fun RequestsPage(repository: DataForgeRepository, onError: (String) -> Unit) {
    val scope = rememberCoroutineScope()
    var projects by remember { mutableStateOf<List<Project>>(emptyList()) }
    var requests by remember { mutableStateOf<List<DatasetRequest>>(emptyList()) }
    var projectId by remember { mutableStateOf("") }
    var requirements by remember { mutableStateOf("") }
    var domain by remember { mutableStateOf("phishing") }
    var records by remember { mutableStateOf("1000") }
    suspend fun reload() {
        try { projects = repository.projects(); requests = repository.requests() }
        catch (e: Exception) { onError(e.message ?: "Request load failed") }
    }
    LaunchedEffect(Unit) { reload() }
    LazyColumn {
        item { Heading("Dataset requests", "Submit requirements and run the real backend pipeline") }
        item {
            Column(Modifier.padding(horizontal = 16.dp)) {
                Text("Select project")
                projects.forEach { p ->
                    Row(verticalAlignment = androidx.compose.ui.Alignment.CenterVertically) {
                        RadioButton(projectId == p.id.toString(), { projectId = p.id.toString() })
                        Text(p.name)
                    }
                }
                OutlinedTextField(requirements, { requirements = it }, label = { Text("Describe your dataset") },
                    modifier = Modifier.fillMaxWidth(), minLines = 3)
                OutlinedTextField(domain, { domain = it }, label = { Text("Domain") }, modifier = Modifier.fillMaxWidth())
                OutlinedTextField(records, { records = it }, label = { Text("Record count") }, modifier = Modifier.fillMaxWidth())
                Text("Domains: phishing, attack_logs, vulnerable_code, user_behavior",
                    style = MaterialTheme.typography.labelSmall)
                Button(enabled = projectId.toIntOrNull() != null && requirements.trim().length >= 3 &&
                    records.toLongOrNull()?.let { it > 0 } == true &&
                    domain in listOf("phishing", "attack_logs", "vulnerable_code", "user_behavior"),
                    onClick = {
                        scope.launch {
                            try {
                                repository.createRequest(DatasetRequestCreate(
                                    project_id = projectId.toInt(), requirements = requirements.trim(),
                                    domain = domain, record_count = records.toLong()
                                ))
                                requirements = ""
                                reload()
                            } catch (e: Exception) { onError(e.message ?: "Submit request failed") }
                        }
                    }) { Text("Submit request") }
            }
        }
        items(requests, key = { it.id }) { req ->
            ElevatedCard(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 5.dp)) {
                Column(Modifier.padding(12.dp)) {
                    Text("Request #" + req.id, fontWeight = FontWeight.SemiBold)
                    Text(req.requirements)
                    Text(req.domain + " • " + req.record_count + " records • " + req.status)
                    Row {
                        TextButton(enabled = req.status == "pending", onClick = {
                            scope.launch {
                                try { repository.runRequest(req.id); reload() }
                                catch (e: Exception) { onError(e.message ?: "Pipeline run failed") }
                            }
                        }) { Text("Run") }
                        TextButton(enabled = req.status == "pending" || req.status == "processing", onClick = {
                            scope.launch {
                                try { repository.cancelRequest(req.id); reload() }
                                catch (e: Exception) { onError(e.message ?: "Cancel failed") }
                            }
                        }) { Text("Cancel") }
                        TextButton(onClick = {
                            scope.launch {
                                try {
                                    val stages = repository.requestStages(req.id)
                                    onError("Request stages returned: " + stages.size)
                                } catch (e: Exception) { onError(e.message ?: "Stage lookup failed") }
                            }
                        }) { Text("Stages") }
                    }
                }
            }
        }
    }
}

@Composable
private fun DiscoveryPage(repository: DataForgeRepository) {
    var sources by remember { mutableStateOf<List<DiscoverySource>>(emptyList()) }
    var query by remember { mutableStateOf("") }
    var domain by remember { mutableStateOf("") }
    var error by remember { mutableStateOf<String?>(null) }
    LaunchedEffect(query, domain) {
        try { sources = repository.discovery(domain.ifBlank { null }, query.ifBlank { null }); error = null }
        catch (e: Exception) { error = e.message }
    }
    Column {
        Heading("Data discovery", "Search registered sources and inspect license status")
        OutlinedTextField(query, { query = it }, label = { Text("Search") },
            modifier = Modifier.fillMaxWidth().padding(horizontal = 16.dp))
        OutlinedTextField(domain, { domain = it }, label = { Text("Domain filter (optional)") },
            modifier = Modifier.fillMaxWidth().padding(horizontal = 16.dp))
        error?.let { Text(it, Modifier.padding(12.dp), color = MaterialTheme.colorScheme.error) }
        LazyColumn {
            items(sources, key = { it.id }) { source ->
                ElevatedCard(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 5.dp)) {
                    Column(Modifier.padding(12.dp)) {
                        Text(source.name, fontWeight = FontWeight.SemiBold)
                        Text(source.platform + " • " + source.domain)
                        Text("License: " + source.license_status)
                        Text(source.source_url, style = MaterialTheme.typography.bodySmall)
                    }
                }
            }
        }
    }
}

@Composable
private fun DatasetsPage(repository: DataForgeRepository, onError: (String) -> Unit) {
    val scope = rememberCoroutineScope()
    var datasets by remember { mutableStateOf<List<Dataset>>(emptyList()) }
    var selected by remember { mutableStateOf<Dataset?>(null) }
    LaunchedEffect(Unit) {
        try { datasets = repository.datasets() } catch (e: Exception) { onError(e.message ?: "Dataset load failed") }
    }
    LazyColumn {
        item { Heading("Datasets", "Inspect quality, provenance and create exports") }
        items(datasets, key = { it.id }) { dataset ->
            ElevatedCard(onClick = { selected = dataset },
                modifier = Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 5.dp)) {
                Column(Modifier.padding(12.dp)) {
                    Text(dataset.name, fontWeight = FontWeight.SemiBold)
                    Text(dataset.domain + " • " + dataset.record_count + " records")
                    Text(dataset.file_format + " • " + dataset.quality_status + " • " + dataset.source_type)
                }
            }
        }
    }
    selected?.let { dataset ->
        var details by remember { mutableStateOf("Loading quality report and lineage…") }
        var format by remember { mutableStateOf("csv") }
        LaunchedEffect(dataset.id) {
            details = try {
                val q = repository.quality(dataset.id)
                val l = repository.lineage(dataset.id)
                "Completeness: " + (q.completeness_score?.toString() ?: "Not reported") +
                    "\nValidity: " + (q.validity_score?.toString() ?: "Not reported") +
                    "\nUniqueness: " + (q.uniqueness_score?.toString() ?: "Not reported") +
                    "\nConsistency: " + (q.consistency_score?.toString() ?: "Not reported") +
                    "\nLineage records: " + l.size
            } catch (e: Exception) { "Quality/lineage unavailable: " + (e.message ?: "unknown error") }
        }
        AlertDialog(onDismissRequest = { selected = null },
            title = { Text(dataset.name) },
            text = {
                Column {
                    Text(details)
                    Spacer(Modifier.height(8.dp))
                    Text("Export format")
                    listOf("csv", "json", "jsonl", "parquet", "xlsx").forEach { f ->
                        Row(verticalAlignment = androidx.compose.ui.Alignment.CenterVertically) {
                            RadioButton(format == f, { format = f })
                            Text(f)
                        }
                    }
                }
            },
            confirmButton = {
                TextButton(onClick = {
                    scope.launch {
                        try {
                            val result = repository.createExport(dataset.id, format)
                            onError("Export #" + result.id + " status: " + result.status)
                            selected = null
                        } catch (e: Exception) { onError(e.message ?: "Export creation failed") }
                    }
                }) { Text("Create export") }
            },
            dismissButton = { TextButton(onClick = { selected = null }) { Text("Close") } }
        )
    }
}
