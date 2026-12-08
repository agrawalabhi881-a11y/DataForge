package com.dataforge.android

import android.content.Context
import android.Manifest
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.content.pm.PackageManager
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import android.content.ContentValues
import android.os.Build
import android.os.Environment
import android.provider.MediaStore
import java.io.File
import java.io.FileOutputStream
import android.content.Intent
import android.net.Uri
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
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
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import com.dataforge.android.data.*
import kotlinx.coroutines.launch

private val secInk = Color(0xFF1C1D1A)
private val secCanvas = Color(0xFFF7F5F0)
private val secMuted = Color(0xFF6B6D66)
private val secCard = Color(0xFFFFFEFB)
private val secLine = Color(0xFFE5E2DA)
private fun secMap(v: Any?): Map<String, Any?> = v as? Map<String, Any?> ?: emptyMap()
private fun secList(v: Any?): List<Any?> = v as? List<Any?> ?: emptyList()
private fun secText(v: Any?): String = v?.toString()?.takeIf { it.isNotBlank() } ?: "—"

@Composable
private fun SecHeader(title: String, subtitle: String) {
    Column(Modifier.fillMaxWidth().padding(horizontal=18.dp, vertical=14.dp)) {
        Text(title, style=MaterialTheme.typography.headlineSmall, fontWeight=FontWeight.Bold, color=secInk)
        Spacer(Modifier.height(4.dp))
        Text(subtitle, style=MaterialTheme.typography.bodySmall, color=secMuted)
    }
}
@Composable
private fun SecCard(content: @Composable ColumnScope.() -> Unit) {
    Card(Modifier.fillMaxWidth().padding(horizontal=16.dp, vertical=6.dp),
        colors=CardDefaults.cardColors(containerColor=secCard),
        border=BorderStroke(1.dp,secLine), shape=RoundedCornerShape(12.dp)) {
        Column(Modifier.padding(15.dp), verticalArrangement=Arrangement.spacedBy(8.dp), content=content)
    }
}

@Composable
fun ForgeDiscoveryParity(repository: DataForgeRepository, onError: (String)->Unit) {
    val context= LocalContext.current
    var query by remember { mutableStateOf("") }
    var domain by remember { mutableStateOf("") }
    var license by remember { mutableStateOf("") }
    var rows by remember { mutableStateOf<List<DiscoverySource>>(emptyList()) }
    var loading by remember { mutableStateOf(true) }
    var refresh by remember { mutableIntStateOf(0) }
    var detail by remember { mutableStateOf<DiscoverySource?>(null) }
    LaunchedEffect(query,domain,refresh) {
        loading=true
        try { rows=repository.discovery(domain.ifBlank{null},query.trim().ifBlank{null}) }
        catch(e:Exception){ onError(e.message ?: "Unable to load registered sources") }
        finally { loading=false }
    }
    val filtered=rows.filter { license.isBlank() || it.license_status==license }
    LazyColumn(contentPadding=PaddingValues(bottom=24.dp)) {
        item { SecHeader("Data Discovery","Explore registered real-data sources and review metadata, licence status and access conditions.") }
        item { SecCard {
            OutlinedTextField(query,{query=it},Modifier.fillMaxWidth(),label={Text("Search sources, platforms or dataset identifiers")},leadingIcon={Icon(Icons.Default.Search,null)},singleLine=true)
            var domainMenu by remember { mutableStateOf(false) }
            var licenseMenu by remember { mutableStateOf(false) }
            Row(horizontalArrangement=Arrangement.spacedBy(8.dp)) {
                Box(Modifier.weight(1f)) {
                    OutlinedButton(onClick={domainMenu=true},modifier=Modifier.fillMaxWidth()){Text(if(domain.isBlank())"All domains" else domain.replace('_',' '),maxLines=1)}
                    DropdownMenu(domainMenu,{domainMenu=false}) {
                        listOf("" to "All domains","phishing" to "Phishing URLs","attack_logs" to "Attack Logs","vulnerable_code" to "Vulnerable Code","user_behavior" to "User Behavior").forEach { o -> DropdownMenuItem(text={Text(o.second)},onClick={domain=o.first;domainMenu=false}) }
                    }
                }
                Box(Modifier.weight(1f)) {
                    OutlinedButton(onClick={licenseMenu=true},modifier=Modifier.fillMaxWidth()){Text(if(license.isBlank())"All licences" else license.replace('_',' '),maxLines=1)}
                    DropdownMenu(licenseMenu,{licenseMenu=false}) {
                        listOf("" to "All licences","verified_open" to "Verified open","unverified" to "Unverified","restricted" to "Restricted").forEach { o -> DropdownMenuItem(text={Text(o.second)},onClick={license=o.first;licenseMenu=false}) }
                    }
                }
            }
            Row(verticalAlignment=Alignment.CenterVertically) {
                Text(if(loading)"Loading sources…" else filtered.size.toString()+" source(s) found",Modifier.weight(1f),color=secMuted,style=MaterialTheme.typography.labelSmall)
                TextButton(onClick={query="";domain="";license="";refresh++}){Text("Clear")}
                IconButton(onClick={refresh++}){Icon(Icons.Default.Refresh,"Refresh")}
            }
        } }
        if(loading)item{LinearProgressIndicator(Modifier.fillMaxWidth().padding(horizontal=18.dp))}
        if(!loading && filtered.isEmpty())item{Text(if(rows.isEmpty())"No registered sources were returned by the discovery service." else "No sources match these filters.",Modifier.padding(22.dp),color=secMuted)}
        items(filtered,key={it.id}) { source ->
            SecCard {
                Row(verticalAlignment=Alignment.CenterVertically) {
                    Column(Modifier.weight(1f)){Text(source.name,fontWeight=FontWeight.SemiBold);Text(source.platform+" · "+source.domain.replace('_',' '),style=MaterialTheme.typography.bodySmall,color=secMuted)}
                    Surface(color=when(source.license_status){"verified_open"->Color(0xFFE7F2DC);"restricted"->Color(0xFFFFE8E4);else->Color(0xFFF0EEE8)},shape=RoundedCornerShape(20.dp)){Text(source.license_status.replace('_',' '),Modifier.padding(horizontal=9.dp,vertical=5.dp),style=MaterialTheme.typography.labelSmall)}
                }
                Text("Identifier: "+(source.dataset_identifier ?: "Not provided"),style=MaterialTheme.typography.labelSmall,color=secMuted)
                source.license_info?.let{Text("Licence: "+it,style=MaterialTheme.typography.bodySmall,color=secMuted)}
                source.access_conditions?.let{Text("Access: "+it,style=MaterialTheme.typography.bodySmall,color=secMuted)}
                Row {
                    TextButton(onClick={detail=source}){Text("View metadata")}
                    TextButton(onClick={runCatching{context.startActivity(Intent(Intent.ACTION_VIEW,Uri.parse(source.source_url)))}.onFailure{onError("Unable to open source URL.")}}){Icon(Icons.Default.OpenInNew,null);Text("Visit source")}
                }
            }
        }
    }
    detail?.let{source->
        AlertDialog(onDismissRequest={detail=null},title={Text(source.name)},text={
            Column(verticalArrangement=Arrangement.spacedBy(6.dp)){
                listOf("Platform" to source.platform,"Domain" to source.domain,"Identifier" to (source.dataset_identifier ?: "Not provided"),"Licence status" to source.license_status,"Licence" to (source.license_info ?: "Not provided"),"Access conditions" to (source.access_conditions ?: "Not provided"),"URL" to source.source_url,"Registered" to source.created_at).forEach{Text(it.first,fontWeight=FontWeight.SemiBold,style=MaterialTheme.typography.labelSmall);Text(it.second,style=MaterialTheme.typography.bodySmall,color=secMuted)}
                if(source.source_metadata.isNotEmpty())Text("Source metadata: "+source.source_metadata,style=MaterialTheme.typography.labelSmall)
            }
        },confirmButton={TextButton(onClick={detail=null}){Text("Close")}})
    }
}

@Composable
fun ForgeIntelligenceParity(repository: DataForgeRepository,onError:(String)->Unit) {
    val scope= rememberCoroutineScope()
    var datasets by remember{mutableStateOf<List<Dataset>>(emptyList())}
    var selected by remember{mutableStateOf<Int?>(null)}
    var left by remember{mutableStateOf<Int?>(null)}
    var right by remember{mutableStateOf<Int?>(null)}
    var profile by remember{mutableStateOf<Map<String,Any?>?>(null)}
    var comparison by remember{mutableStateOf<Map<String,Any?>?>(null)}
    var loading by remember{mutableStateOf(true)}
    var busy by remember{mutableStateOf(false)}
    var error by remember{mutableStateOf("")}
    LaunchedEffect(Unit){try{datasets=repository.datasets();selected=datasets.firstOrNull()?.id;left=selected;right=datasets.getOrNull(1)?.id}catch(e:Exception){error=e.message ?: "Unable to load datasets"}finally{loading=false}}
    LazyColumn(contentPadding=PaddingValues(bottom=24.dp)){
        item{SecHeader("Dataset Intelligence","Profile actual stored records, inspect validation findings and compare dataset versions.")}
        if(loading)item{LinearProgressIndicator(Modifier.fillMaxWidth().padding(horizontal=18.dp))}
        if(error.isNotBlank())item{Text(error,Modifier.padding(horizontal=18.dp),color=Color(0xFFB42318),style=MaterialTheme.typography.bodySmall)}
        if(!loading&&datasets.isEmpty())item{Text("No datasets available to analyze. Create a dataset first.",Modifier.padding(22.dp),color=secMuted)}
        item{SecCard{
            Row(verticalAlignment=Alignment.CenterVertically){Icon(Icons.Default.Analytics,null);Text("Dataset profiler and validation",fontWeight=FontWeight.SemiBold)}
            Text("Analyze the persisted dataset file. All metrics and findings below come from the profiling API.",style=MaterialTheme.typography.bodySmall,color=secMuted)
            var menu by remember{mutableStateOf(false)}
            Box{
                OutlinedButton(onClick={menu=true},modifier=Modifier.fillMaxWidth(),enabled=datasets.isNotEmpty()){Text(datasets.firstOrNull{it.id==selected}?.name ?: "Choose dataset",Modifier.weight(1f));Icon(Icons.Default.ArrowDropDown,null)}
                DropdownMenu(menu,{menu=false}){datasets.forEach{ds->DropdownMenuItem(text={Text(ds.name+" · #"+ds.id)},onClick={selected=ds.id;profile=null;menu=false})}}
            }
            Button(enabled=selected!=null&&!busy,onClick={val id=selected ?: return@Button;busy=true;error="";profile=null;scope.launch{try{profile=repository.profile(id)}catch(e:Exception){error=e.message ?: "Profiling failed"}finally{busy=false}}},colors=ButtonDefaults.buttonColors(containerColor=secInk)){
                if(busy)CircularProgressIndicator(Modifier.size(16.dp),color=Color.White,strokeWidth=2.dp) else Icon(Icons.Default.QueryStats,null)
                Spacer(Modifier.width(8.dp));Text("Analyze dataset")
            }
            profile?.let{p->
                val validation=secMap(p["validation"])
                val metrics=listOf("Records profiled" to secText(p["record_count"]),"Columns" to secText(p["column_count"]),"Duplicate rows" to secText(p["duplicate_records"]),"Missing cells" to secText(validation["missing_cells"]))
                metrics.chunked(2).forEach{pair->Row(horizontalArrangement=Arrangement.spacedBy(8.dp)){pair.forEach{m->Surface(Modifier.weight(1f),color=secCanvas,shape=RoundedCornerShape(8.dp)){Column(Modifier.padding(10.dp)){Text(m.first,style=MaterialTheme.typography.labelSmall,color=secMuted);Text(m.second,style=MaterialTheme.typography.titleLarge,fontWeight=FontWeight.Bold)}}}}}
                if(p["truncated"]==true)Text("Profiling was limited to the first 200,000 rows.",style=MaterialTheme.typography.labelSmall,color=secMuted)
                Text("Validation findings",fontWeight=FontWeight.SemiBold)
                val checks=secList(validation["checks"])
                if(checks.isEmpty())Text("No validation checks were returned.",style=MaterialTheme.typography.bodySmall,color=secMuted)
                checks.forEach{item->val c=secMap(item);Column{Row(verticalAlignment=Alignment.CenterVertically){Column(Modifier.weight(1f)){Text(secText(c["name"]),fontWeight=FontWeight.Medium,style=MaterialTheme.typography.bodySmall);Text(secText(c["message"]),style=MaterialTheme.typography.labelSmall,color=secMuted)};Text(secText(c["status"]),style=MaterialTheme.typography.labelSmall)};HorizontalDivider(color=secLine)}}
                var expanded by remember{mutableStateOf(false)}
                TextButton(onClick={expanded=!expanded}){Text(if(expanded)"Hide column details" else "Show column details and preview")}
                if(expanded){
                    secList(p["columns"]).forEach{item->val c=secMap(item);Column(Modifier.fillMaxWidth().background(secCanvas,RoundedCornerShape(8.dp)).padding(10.dp)){Text(secText(c["name"]),fontWeight=FontWeight.Medium);Text("Type: "+secText(c["dtype"])+" · Missing: "+secText(c["missing"])+" ("+secText(c["missing_percent"])+"%) · Unique: "+secText(c["unique"]),style=MaterialTheme.typography.labelSmall,color=secMuted);Text("Statistics: "+secText(c["numeric"] ?: c["top_values"]),style=MaterialTheme.typography.labelSmall,color=secMuted)}}
                    Text("Record preview",fontWeight=FontWeight.SemiBold)
                    Text(secText(p["preview"]),style=MaterialTheme.typography.labelSmall,color=secMuted)
                    secList(validation["limitations"]).forEach{Text("• "+secText(it),style=MaterialTheme.typography.labelSmall,color=secMuted)}
                }
            }
        }}
        item{SecCard{
            Row(verticalAlignment=Alignment.CenterVertically){Icon(Icons.Default.CompareArrows,null);Text("Dataset comparison",fontWeight=FontWeight.SemiBold)}
            Text("Compare schema, labels and quality characteristics from two stored datasets.",style=MaterialTheme.typography.bodySmall,color=secMuted)
            var leftMenu by remember{mutableStateOf(false)}
            var rightMenu by remember{mutableStateOf(false)}
            Box{OutlinedButton(onClick={leftMenu=true},modifier=Modifier.fillMaxWidth()){Text(datasets.firstOrNull{it.id==left}?.name ?: "First dataset",Modifier.weight(1f));Icon(Icons.Default.ArrowDropDown,null)};DropdownMenu(leftMenu,{leftMenu=false}){datasets.forEach{ds->DropdownMenuItem(text={Text(ds.name)},onClick={left=ds.id;comparison=null;leftMenu=false})}}}
            Box{OutlinedButton(onClick={rightMenu=true},modifier=Modifier.fillMaxWidth()){Text(datasets.firstOrNull{it.id==right}?.name ?: "Second dataset",Modifier.weight(1f));Icon(Icons.Default.ArrowDropDown,null)};DropdownMenu(rightMenu,{rightMenu=false}){datasets.forEach{ds->DropdownMenuItem(text={Text(ds.name)},onClick={right=ds.id;comparison=null;rightMenu=false})}}}
            Button(enabled=!busy&&left!=null&&right!=null&&left!=right,onClick={val a=left ?: return@Button;val b=right ?: return@Button;busy=true;error="";comparison=null;scope.launch{try{comparison=repository.compare(a,b)}catch(e:Exception){error=e.message ?: "Comparison failed"}finally{busy=false}}},colors=ButtonDefaults.buttonColors(containerColor=secInk)){Text("Compare datasets")}
            comparison?.let{c->val schema=secMap(c["schema"]);val quality=secMap(c["quality"]);Text("Schema differences",fontWeight=FontWeight.SemiBold);listOf("common_columns" to "Shared columns","left_only" to "Only in first","right_only" to "Only in second").forEach{pair->Text(pair.second+": "+secList(schema[pair.first]).joinToString().ifBlank{"None"},style=MaterialTheme.typography.bodySmall)};Text("Record quality",fontWeight=FontWeight.SemiBold);quality.forEach{Text(it.key.replace('_',' ')+": "+secText(it.value),style=MaterialTheme.typography.bodySmall,color=secMuted)};secList(c["limitations"]).forEach{Text("• "+secText(it),style=MaterialTheme.typography.labelSmall,color=secMuted)}}
        }}
    }
}

private data class CanonicalField(val name:String,val type:String,val meaning:String,val range:String)
private data class CanonicalDomain(val title:String,val key:String,val description:String,val labels:List<Pair<String,String>>,val fields:List<CanonicalField>)
private val canonicalDomains=listOf(
CanonicalDomain("Phishing URLs","phishing_urls","URL and domain characteristics used to distinguish benign browsing from suspicious or malicious links.",listOf("benign" to "Ordinary, non-deceptive URL.","suspicious" to "Unusual or potentially deceptive URL characteristics.","malicious" to "Simulated phishing or credential-harvesting threat."),listOf(
CanonicalField("record_id","string","Unique URL record identifier.","Required; non-empty."),CanonicalField("url","string","Full URL being classified.","Required; non-empty."),CanonicalField("domain","string | null","Host/domain extracted from URL.","Optional valid host text."),CanonicalField("url_length","integer | null","Number of characters in URL.","≥ 0."),CanonicalField("domain_length","integer | null","Number of characters in domain.","≥ 0."),CanonicalField("subdomain_count","integer | null","Number of subdomain levels.","≥ 0."),CanonicalField("path_depth","integer | null","Number of path segments.","≥ 0."),CanonicalField("https","boolean | null","Whether URL uses HTTPS.","true / false."),CanonicalField("has_ip_address","boolean | null","Whether URL host is an IP address.","true / false."),CanonicalField("dot_count","integer | null","Number of literal dots in URL.","≥ 0."),CanonicalField("entropy","number | null","Entropy of URL character distribution.","≥ 0."))),
CanonicalDomain("Attack Logs","attack_logs","Security events used to analyze activity, attack progression and network behavior.",listOf("normal" to "Expected or routine system activity.","suspicious" to "Unusual activity that may indicate probing or policy violations.","malicious" to "Activity associated with an attack or harmful action."),listOf(
CanonicalField("event_id","string","Unique event identifier.","Required; non-empty."),CanonicalField("timestamp","datetime | null","Time the event occurred.","Optional ISO 8601 datetime."),CanonicalField("source_ip","string | null","Origin IP address.","IPv4 or IPv6 text."),CanonicalField("destination_ip","string | null","Destination IP address.","IPv4 or IPv6 text."),CanonicalField("source_port","integer | null","Origin network port.","0–65535."),CanonicalField("destination_port","integer | null","Destination network port.","0–65535."),CanonicalField("protocol","string | null","Network or application protocol.","e.g. TCP, UDP, HTTP."),CanonicalField("event_type","string | null","Normalized event name.","Source-specific vocabulary."),CanonicalField("attack_stage","string | null","Attack lifecycle stage, when known.","Source-specific vocabulary."),CanonicalField("session_id / campaign_id","string | null","Identifiers linking related events.","Optional text identifiers."))),
CanonicalDomain("Vulnerable Code","vulnerable_code","Code samples used to study insecure implementation patterns and safer counterparts.",listOf("vulnerable" to "Code contains an identified weakness or unsafe pattern.","secure" to "Code demonstrates a safer implementation or mitigation."),listOf(
CanonicalField("code_id","string","Unique code sample identifier.","Required; non-empty."),CanonicalField("code_snippet","string","Source code sample.","Required; non-empty."),CanonicalField("programming_language","string | null","Language used by snippet.","e.g. Python, Java, JavaScript."),CanonicalField("vulnerability_type","string | null","Weakness category demonstrated.","e.g. sql_injection."),CanonicalField("cwe_id","string | null","Common Weakness Enumeration identifier.","Commonly CWE-NNN."),CanonicalField("vulnerable_lines","integer[] | null","Line numbers associated with weakness.","List of integer line numbers."))),
CanonicalDomain("User Behavior","user_behavior","User activity events used to model normal workflows and detect anomalous behavior.",listOf("normal" to "Expected activity consistent with ordinary workflows.","suspicious" to "Unusual activity that may warrant investigation.","malicious" to "Activity representing an unauthorized or harmful action."),listOf(
CanonicalField("event_id","string","Unique activity event identifier.","Required; non-empty."),CanonicalField("user_id","string | null","Pseudonymous user identifier.","Optional text identifier."),CanonicalField("timestamp","datetime | null","Time activity occurred.","Optional ISO 8601 datetime."),CanonicalField("session_id","string | null","Identifier for user session.","Optional text identifier."),CanonicalField("activity_type","string | null","Action performed by user.","Source-specific vocabulary."),CanonicalField("device","string | null","Device or client context.","e.g. desktop or mobile."),CanonicalField("resource","string | null","Page, endpoint or resource accessed.","Optional path or text."),CanonicalField("duration","number | null","Duration of activity or session.","≥ 0; unit depends on source."),CanonicalField("anomaly_score","number | null","Normalized anomaly score.","0–1 inclusive.")))
)

@Composable
fun ForgeDictionaryParity(repository:DataForgeRepository,onError:(String)->Unit){
    var query by remember{mutableStateOf("")}
    var open by remember{mutableStateOf("phishing_urls")}
    var datasets by remember{mutableStateOf<List<Dataset>>(emptyList())}
    var loading by remember{mutableStateOf(true)}
    LaunchedEffect(Unit){try{datasets=repository.datasets()}catch(e:Exception){onError(e.message ?: "Unable to load dataset schemas")}finally{loading=false}}
    val domains=canonicalDomains.map{d->d.copy(fields=d.fields.filter{query.isBlank()||listOf(it.name,it.type,it.meaning,it.range,d.title).any{v->v.contains(query,true)}},labels=d.labels.filter{query.isBlank()||it.first.contains(query,true)||it.second.contains(query,true)})}.filter{query.isBlank()||it.fields.isNotEmpty()||it.labels.isNotEmpty()||it.title.contains(query,true)}
    val registered=datasets.flatMap{d->d.features.map{Triple(it,d.name,d.domain)}}.distinctBy{it.first.lowercase()}.filter{query.isBlank()||it.first.contains(query,true)||it.second.contains(query,true)||it.third.contains(query,true)}
    LazyColumn(contentPadding=PaddingValues(bottom=24.dp)){
        item{SecHeader("Data Dictionary","Search canonical fields, labels, types and permissible formats across DataForge's four domains.")}
        item{SecCard{
            OutlinedTextField(query,{query=it},Modifier.fillMaxWidth(),label={Text("Search fields, types, labels or meaning")},leadingIcon={Icon(Icons.Default.Search,null)},singleLine=true)
            Text("Fields shared across all domains",fontWeight=FontWeight.SemiBold)
            listOf(Triple("source_type","string enum · real, synthetic, unknown","Record origin category."),Triple("source_id","string | null","Optional source dataset or record identifier."),Triple("label","string | null","Domain-specific class; vocabulary depends on domain and source.")).forEach{f->Column(Modifier.fillMaxWidth().background(secCanvas,RoundedCornerShape(8.dp)).padding(10.dp)){Text(f.first,fontWeight=FontWeight.Medium);Text(f.second,style=MaterialTheme.typography.labelSmall,color=secMuted);Text(f.third,style=MaterialTheme.typography.bodySmall)}}
            Text("Required identifiers: record_id (Phishing URLs), event_id (Attack Logs and User Behavior), code_id (Vulnerable Code).",style=MaterialTheme.typography.labelSmall,color=secMuted)
        }}
        item{SecHeader("Canonical domain schemas","Definitions mirrored from the website's Data Dictionary.")}
        items(domains,key={it.key}){d->SecCard{
            Row(verticalAlignment=Alignment.CenterVertically){Column(Modifier.weight(1f)){Text(d.title,fontWeight=FontWeight.SemiBold);Text(d.description,style=MaterialTheme.typography.bodySmall,color=secMuted)};TextButton(onClick={open=if(open==d.key)"" else d.key}){Text(if(open==d.key)"Hide" else "View")}}
            if(open==d.key){Text("Labels",fontWeight=FontWeight.SemiBold);d.labels.forEach{l->Text(l.first+" — "+l.second,style=MaterialTheme.typography.bodySmall)}
                Text("Fields · "+d.fields.size,fontWeight=FontWeight.SemiBold)
                d.fields.forEach{f->Column(Modifier.fillMaxWidth().background(secCanvas,RoundedCornerShape(8.dp)).padding(10.dp),verticalArrangement=Arrangement.spacedBy(3.dp)){Row(verticalAlignment=Alignment.CenterVertically){Text(f.name,Modifier.weight(1f),fontWeight=FontWeight.Medium);Text(f.type,style=MaterialTheme.typography.labelSmall,color=secMuted)};Text(f.meaning,style=MaterialTheme.typography.bodySmall);Text("Range / format: "+f.range,style=MaterialTheme.typography.labelSmall,color=secMuted)}}
            }
        }}
        item{SecHeader("Registered dataset schemas","Feature names returned by your own datasets, separate from the canonical reference.")}
        if(loading)item{LinearProgressIndicator(Modifier.fillMaxWidth().padding(horizontal=18.dp))}
        if(!loading&&registered.isEmpty())item{Text("No registered dataset features match this search yet.",Modifier.padding(20.dp),color=secMuted)}
        items(registered,key={it.first+it.second}){f->SecCard{Text(f.first,fontWeight=FontWeight.Medium);Text(f.second,style=MaterialTheme.typography.bodySmall,color=secMuted);Text(f.third.replace('_',' '),style=MaterialTheme.typography.labelSmall,color=secMuted)}}
    }
}

@Composable
fun ForgeAboutParity(){
    LazyColumn(contentPadding=PaddingValues(bottom=24.dp)){
        item{SecHeader("About DataForge","An AI-assisted platform for collecting, preparing and generating structured datasets.")}
        item{SecCard{Surface(color=Color(0xFFEAF4DD),shape=RoundedCornerShape(8.dp)){Text("DATA ENGINEERING WORKSPACE",Modifier.padding(horizontal=10.dp,vertical=7.dp),color=Color(0xFF416B20),style=MaterialTheme.typography.labelSmall,fontWeight=FontWeight.Bold)};Text("From a dataset idea to data you can inspect and use.",style=MaterialTheme.typography.headlineSmall,fontWeight=FontWeight.Bold);Text("DataForge helps teams translate plain-language requirements into structured datasets. It combines requirement parsing, source discovery, data acquisition and processing, synthetic generation, quality validation, provenance tracking and export workflows in one workspace.",style=MaterialTheme.typography.bodyMedium,color=secMuted)}}
        item{SecHeader("Platform capabilities","The end-to-end DataForge workflow.")}
        listOf("Understand requirements" to "Turn natural-language requests into structured fields, labels and constraints.","Discover and prepare data" to "Find candidate sources, acquire available records and normalize data before combining.","Fill data gaps" to "Use real-only, synthetic-only, mixed or adaptive generation strategies.","Validate and track lineage" to "Assess dataset quality and retain source information so real and synthetic records remain distinguishable.").forEach{item{SecCard{Text(it.first,fontWeight=FontWeight.SemiBold);Text(it.second,style=MaterialTheme.typography.bodySmall,color=secMuted)}}}
        item{SecHeader("Supported data domains","")}
        listOf("Phishing URLs" to "URL and domain indicators for benign, suspicious and malicious links.","Attack Logs" to "Security events, network context and attack activity.","Vulnerable Code" to "Secure and vulnerable code examples with weakness metadata.","User Behavior" to "User activity events and anomaly-related signals.").forEach{item{SecCard{Text(it.first,fontWeight=FontWeight.SemiBold);Text(it.second,style=MaterialTheme.typography.bodySmall,color=secMuted)}}}
        item{Text("Actual source availability and generation outcomes depend on configured providers and data sources.",Modifier.padding(18.dp),style=MaterialTheme.typography.labelSmall,color=secMuted)}
    }
}

@Composable
fun ForgeFeedbackParity(){
    val context= LocalContext.current
    val url="https://docs.google.com/forms/d/e/1FAIpQLSf47GTVNt98zaB6_qD5PeWjIhopeOakhqQdAHK4Ljj2Eq25EA/viewform"
    Column(Modifier.fillMaxSize()){
        SecHeader("Give Feedback","Help improve DataForge by sharing your experience, reporting issues or suggesting features.")
        SecCard{
            Icon(Icons.Default.Forum,null,tint=secInk)
            Text("Share your feedback",fontWeight=FontWeight.SemiBold)
            Text("Your feedback helps improve dataset collection, processing, quality assessment and synthetic data generation. The official feedback form is hosted securely by Google Forms.",style=MaterialTheme.typography.bodySmall,color=secMuted)
            Button(onClick={runCatching{context.startActivity(Intent(Intent.ACTION_VIEW,Uri.parse(url))) }},modifier=Modifier.fillMaxWidth(),colors=ButtonDefaults.buttonColors(containerColor=secInk)){Text("Open feedback form",color=Color.White);Spacer(Modifier.width(8.dp));Icon(Icons.Default.OpenInNew,null,tint=Color.White)}
            Text("The form opens outside the app. Do not include passwords, API keys or confidential information.",style=MaterialTheme.typography.labelSmall,color=secMuted)
        }
    }
}

@Composable
fun ForgeSettingsParity(user:User){
    val context= LocalContext.current
    val prefs= remember{context.getSharedPreferences("dataforge_workspace_preferences",Context.MODE_PRIVATE)}
    var strategy by remember{mutableStateOf(prefs.getString("default_strategy","adaptive") ?: "adaptive")}
    var format by remember{mutableStateOf(prefs.getString("default_format","csv") ?: "csv")}
    var confirm by remember{mutableStateOf(prefs.getBoolean("confirm_before_run",true))}
    var saved by remember{mutableStateOf(false)}
    fun persist(){prefs.edit().putString("default_strategy",strategy).putString("default_format",format).putBoolean("confirm_before_run",confirm).apply();saved=true}
    LazyColumn(contentPadding=PaddingValues(bottom=24.dp)){
        item{SecHeader("Settings","Manage account information and local workspace defaults. Server connection settings are managed by deployment.")}
        item{SecCard{Row(verticalAlignment=Alignment.CenterVertically){Icon(Icons.Default.AccountCircle,null);Text("Account",fontWeight=FontWeight.SemiBold)};Text(user.name,fontWeight=FontWeight.Medium);Text(user.email,style=MaterialTheme.typography.bodySmall,color=secMuted);Text("Your account is managed through the configured Google sign-in provider.",style=MaterialTheme.typography.labelSmall,color=secMuted)}}
        item{SecCard{
            Row(verticalAlignment=Alignment.CenterVertically){Icon(Icons.Default.Storage,null);Text("Dataset creation defaults",fontWeight=FontWeight.SemiBold)}
            Text("These preferences preselect options when creating a dataset. You can change them for each request.",style=MaterialTheme.typography.bodySmall,color=secMuted)
            Text("Default generation strategy",fontWeight=FontWeight.SemiBold,style=MaterialTheme.typography.labelMedium)
            listOf("adaptive" to "Adaptive","real_only" to "Real data only","synthetic_only" to "Synthetic only","real_plus_synthetic" to "Mixed data").forEach{o->Row(Modifier.fillMaxWidth().clickable{strategy=o.first;saved=false},verticalAlignment=Alignment.CenterVertically){RadioButton(strategy==o.first,{strategy=o.first;saved=false});Text(o.second,style=MaterialTheme.typography.bodySmall)}}
            Text(when(strategy){"adaptive"->"Let DataForge choose based on real-data coverage and quality.";"real_only"->"Do not generate synthetic records.";"synthetic_only"->"Generate records without acquiring real datasets.";else->"Combine real and synthetic records to meet the target."},style=MaterialTheme.typography.labelSmall,color=secMuted)
            HorizontalDivider(color=secLine)
            Text("Default output format",fontWeight=FontWeight.SemiBold,style=MaterialTheme.typography.labelMedium)
            Row(horizontalArrangement=Arrangement.spacedBy(4.dp)){listOf("csv","json","jsonl","parquet","xlsx").forEach{o->FilterChip(selected=format==o,onClick={format=o;saved=false},label={Text(o.uppercase())})}}
        }}
        item{SecCard{Row(verticalAlignment=Alignment.CenterVertically){Column(Modifier.weight(1f)){Text("Pipeline safety",fontWeight=FontWeight.SemiBold);Text("Confirm before starting a pending request.",style=MaterialTheme.typography.bodySmall,color=secMuted)};Switch(checked=confirm,onCheckedChange={confirm=it;saved=false})}}}
        item{SecCard{Text("Backend connection",fontWeight=FontWeight.SemiBold);Text("The app uses the shared DataForge backend. API base URL and server credentials are deployment-managed and cannot be changed here.",style=MaterialTheme.typography.bodySmall,color=secMuted);Surface(color=Color(0xFFE7F2DC),shape=RoundedCornerShape(20.dp)){Text("Shared backend · API managed",Modifier.padding(horizontal=10.dp,vertical=6.dp),style=MaterialTheme.typography.labelSmall,color=Color(0xFF416B20))}}}
        item{Column(Modifier.fillMaxWidth().padding(horizontal=16.dp,vertical=8.dp)){Button(onClick={persist()},modifier=Modifier.fillMaxWidth(),colors=ButtonDefaults.buttonColors(containerColor=secInk)){Icon(Icons.Default.Save,null);Spacer(Modifier.width(8.dp));Text("Save preferences",color=Color.White)};if(saved)Text("Preferences saved on this device.",Modifier.padding(top=8.dp),color=Color(0xFF416B20),style=MaterialTheme.typography.bodySmall);Text("Preferences are stored locally on this device. They do not change server configuration or affect other users.",Modifier.padding(top=8.dp),style=MaterialTheme.typography.labelSmall,color=secMuted)}}
    }
}


@Composable
fun ForgeExportsParity(repository:DataForgeRepository,onError:(String)->Unit){
    val context=LocalContext.current
    val scope= rememberCoroutineScope()
    var rows by remember{mutableStateOf<List<Pair<Dataset,List<DataExport>>>>(emptyList())}
    var loading by remember{mutableStateOf(true)}
    var busy by remember{mutableStateOf<Int?>(null)}
    var message by remember{mutableStateOf<String?>(null)}
    var query by remember{mutableStateOf("")}
    var status by remember{mutableStateOf("")}
    var refresh by remember{mutableIntStateOf(0)}
    var pendingDownloadNotification by remember{mutableStateOf<Pair<String,Int>?>(null)}

    fun postDownloadNotification(fileName:String, exportId:Int) {
        val manager=context.getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
        val channelId="dataforge_downloads"
        if(Build.VERSION.SDK_INT>=Build.VERSION_CODES.O) {
            manager.createNotificationChannel(NotificationChannel(channelId,"Dataset downloads",NotificationManager.IMPORTANCE_DEFAULT))
        }
        val builder=if(Build.VERSION.SDK_INT>=Build.VERSION_CODES.O) Notification.Builder(context,channelId) else Notification.Builder(context)
        manager.notify(exportId,builder.setSmallIcon(android.R.drawable.stat_sys_download_done)
            .setContentTitle("Dataset downloaded")
            .setContentText("$fileName saved to Downloads/DataForge")
            .setAutoCancel(true).build())
    }
    val notificationPermissionLauncher=rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { granted ->
        val pending=pendingDownloadNotification
        if(granted && pending!=null) postDownloadNotification(pending.first,pending.second)
        pendingDownloadNotification=null
    }
    fun notifyDownloadCompleted(fileName:String, exportId:Int) {
        if(Build.VERSION.SDK_INT>=33 && context.checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS)!=PackageManager.PERMISSION_GRANTED) {
            pendingDownloadNotification=fileName to exportId
            notificationPermissionLauncher.launch(Manifest.permission.POST_NOTIFICATIONS)
        } else {
            postDownloadNotification(fileName,exportId)
        }
    }
    LaunchedEffect(refresh){
        loading=true;message=null
        try{val ds=repository.datasets();rows=ds.map{it to repository.exports(it.id)}}
        catch(e:Exception){message=e.message ?: "Unable to load exports"}
        finally{loading=false}
    }
    val filtered=rows.filter{(ds,ex)->query.isBlank()||ds.name.contains(query,true)||ds.dataset_code.orEmpty().contains(query,true)||ex.any{it.file_format.contains(query,true)||it.id.toString().contains(query)}}
        .map{pair->pair.first to pair.second.filter{status.isBlank()||it.status.equals(status,true)}}
    val allExports=rows.flatMap{it.second}
    LazyColumn(contentPadding=PaddingValues(bottom=24.dp)){
        item{SecHeader("Exports","Create, track and download export files generated from validated DataForge datasets.")}
        item{SecCard{
            OutlinedTextField(query,{query=it},Modifier.fillMaxWidth(),label={Text("Search datasets or export records")},leadingIcon={Icon(Icons.Default.Search,null)},singleLine=true)
            var menu by remember{mutableStateOf(false)}
            Box{OutlinedButton(onClick={menu=true},modifier=Modifier.fillMaxWidth()){Text(if(status.isBlank())"All export statuses" else status.replace('_',' '));Spacer(Modifier.weight(1f));Icon(Icons.Default.ArrowDropDown,null)}
                DropdownMenu(menu,{menu=false}){listOf("" to "All statuses","pending" to "Pending","processing" to "Processing","completed" to "Completed","failed" to "Failed").forEach{o->DropdownMenuItem(text={Text(o.second)},onClick={status=o.first;menu=false})}}}
            Row(verticalAlignment=Alignment.CenterVertically){Column(Modifier.weight(1f)){Text(allExports.size.toString()+" export record(s)",fontWeight=FontWeight.SemiBold);Text(allExports.count{it.status=="completed"}.toString()+" completed · "+allExports.count{it.status=="failed"}.toString()+" failed",style=MaterialTheme.typography.labelSmall,color=secMuted)};IconButton(onClick={refresh++}){Icon(Icons.Default.Refresh,"Refresh exports")}}
        }}
        if(message!=null)item{SecCard{Text(message!!,color=if(message!!.startsWith("Saved ")) Color(0xFF397A2B) else Color(0xFFB42318),style=MaterialTheme.typography.bodySmall)}}
        if(loading)item{LinearProgressIndicator(Modifier.fillMaxWidth().padding(horizontal=18.dp))}
        if(!loading&&filtered.isEmpty())item{Text(if(rows.isEmpty())"No datasets are available. Create a dataset before requesting an export." else "No datasets or export records match this search.",Modifier.padding(22.dp),color=secMuted)}
        items(filtered,key={it.first.id}){(dataset,exports)->
            SecCard{
                Row(verticalAlignment=Alignment.CenterVertically){Column(Modifier.weight(1f)){Text(dataset.name,fontWeight=FontWeight.SemiBold);Text((dataset.dataset_code ?: "Dataset #"+dataset.id)+" · "+dataset.quality_status,style=MaterialTheme.typography.labelSmall,color=secMuted)};Text(dataset.record_count.toString()+" rows",style=MaterialTheme.typography.labelSmall,color=secMuted)}
                Text("Create export",fontWeight=FontWeight.Medium,style=MaterialTheme.typography.labelMedium)
                Row(horizontalArrangement=Arrangement.spacedBy(4.dp),modifier=Modifier.fillMaxWidth()){
                    listOf("csv","json","jsonl","parquet","xlsx").forEach{format->
                        FilterChip(selected=false,enabled=busy!=dataset.id&&dataset.quality_status=="validated",onClick={scope.launch{busy=dataset.id;message=null;try{repository.createExport(dataset.id,format);refresh++}catch(e:Exception){message=e.message ?: "Export creation failed"}finally{busy=null}}},label={Text(format.uppercase())})
                    }
                }
                if(dataset.quality_status!="validated")Text("Exports are available only for validated datasets.",style=MaterialTheme.typography.labelSmall,color=secMuted)
                if(exports.isEmpty())Text("No exports requested for this dataset.",style=MaterialTheme.typography.bodySmall,color=secMuted)
                exports.forEach{ex->
                    HorizontalDivider(color=secLine)
                    Row(verticalAlignment=Alignment.CenterVertically){
                        Column(Modifier.weight(1f),verticalArrangement=Arrangement.spacedBy(2.dp)){
                            Text(ex.file_format.uppercase()+" · Export #"+ex.id,fontWeight=FontWeight.Medium,style=MaterialTheme.typography.bodySmall)
                            Text(ex.status.replace('_',' '),style=MaterialTheme.typography.labelSmall,color=when(ex.status){"completed"->Color(0xFF397A2B);"failed"->Color(0xFFB42318);else->secMuted})
                            ex.error_message?.let{Text(it,style=MaterialTheme.typography.labelSmall,color=Color(0xFFB42318))}
                            Text("Created "+ex.created_at.take(16).replace('T',' '),style=MaterialTheme.typography.labelSmall,color=secMuted)
                        }
                        if(ex.status=="completed")TextButton(enabled=busy!=ex.id,onClick={
                            scope.launch{
                                busy=ex.id;message=null
                                try{
                                    val body=repository.downloadExport(ex.id)
                                    val name="dataforge-export-"+ex.id+"."+ex.file_format
                                    if(Build.VERSION.SDK_INT>=Build.VERSION_CODES.Q){
                                        val mime=when(ex.file_format){"json"->"application/json";"jsonl"->"application/x-ndjson";"xlsx"->"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet";"parquet"->"application/octet-stream";else->"text/csv"}
                                        val values=ContentValues().apply{put(MediaStore.Downloads.DISPLAY_NAME,name);put(MediaStore.Downloads.MIME_TYPE,mime);put(MediaStore.Downloads.RELATIVE_PATH,Environment.DIRECTORY_DOWNLOADS+"/DataForge");put(MediaStore.Downloads.IS_PENDING,1)}
                                        val uri=context.contentResolver.insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI,values) ?: error("Could not create Downloads file")
                                        try{context.contentResolver.openOutputStream(uri).use{out->if(out==null)error("Could not open Downloads file");body.byteStream().use{input->input.copyTo(out)}};val done=ContentValues().apply{put(MediaStore.Downloads.IS_PENDING,0)};context.contentResolver.update(uri,done,null,null)}
                                        catch(t:Throwable){context.contentResolver.delete(uri,null,null);throw t}
                                    }else{
                                        val dir=File(context.getExternalFilesDir(Environment.DIRECTORY_DOWNLOADS),"DataForge");dir.mkdirs()
                                        FileOutputStream(File(dir,name)).use{out->body.byteStream().use{input->input.copyTo(out)}}
                                    }
                                    message="Saved "+name+" to Downloads/DataForge"
                                    notifyDownloadCompleted(name,ex.id)
                                }catch(e:Exception){message=e.message ?: "Download failed"}
                                finally{busy=null}
                            }
                        }){Text("Download")}
                    }
                }
            }
        }
    }
}
