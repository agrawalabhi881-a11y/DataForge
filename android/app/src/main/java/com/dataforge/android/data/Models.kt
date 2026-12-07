package com.dataforge.android.data

data class User(val id: Int, val name: String, val email: String, val picture_url: String? = null)
data class DashboardStats(
    val projects: Map<String, Int> = emptyMap(),
    val requests: Map<String, Int> = emptyMap(),
    val strategies: Map<String, Int> = emptyMap(),
    val datasets: Map<String, Int> = emptyMap(),
    val total_dataset_records: Long = 0,
    val exports: Int = 0
)
data class Project(val id: Int, val name: String, val description: String? = null,
    val status: String, val owner_id: Int, val created_at: String)
data class ProjectCreate(val name: String, val description: String? = null)
data class DatasetRequest(
    val id: Int, val project_id: Int, val requirements: String, val domain: String,
    val record_count: Long, val required_features: List<String> = emptyList(),
    val required_labels: List<String> = emptyList(), val output_format: String,
    val strategy: String? = null, val status: String, val created_at: String
)
data class DatasetRequestCreate(
    val project_id: Int, val requirements: String, val domain: String, val record_count: Long,
    val required_features: List<String> = emptyList(), val required_labels: List<String> = emptyList(),
    val output_format: String = "csv", val strategy: String? = null
)
data class RequestStatus(val id: Int, val status: String, val strategy: String? = null)
data class PipelineStage(
    val id: Int? = null, val stage: String? = null, val name: String? = null,
    val status: String? = null, val message: String? = null
)
data class Dataset(
    val id: Int, val dataset_code: String? = null, val project_id: Int, val request_id: Int? = null,
    val name: String, val domain: String, val dataset_type: String, val record_count: Long,
    val features: List<String> = emptyList(), val storage_uri: String? = null, val file_format: String,
    val stage: String, val source_type: String, val quality_status: String,
    val schema_version: String, val created_at: String
)
data class DiscoverySource(
    val id: Int, val name: String, val platform: String, val source_url: String,
    val dataset_identifier: String? = null, val domain: String, val license_info: String? = null,
    val license_status: String, val access_conditions: String? = null,
    val source_metadata: Map<String, Any?> = emptyMap(), val created_at: String
)
data class QualityReport(
    val id: Int, val dataset_id: Int, val completeness_score: Double? = null,
    val validity_score: Double? = null, val uniqueness_score: Double? = null,
    val consistency_score: Double? = null, val class_distribution: Map<String, Any?> = emptyMap(),
    val validation_results: Map<String, Any?> = emptyMap(), val warnings: List<Any?> = emptyList(),
    val report_location: String? = null, val created_at: String
)
data class Lineage(
    val id: Int, val dataset_id: Int, val record_ref: String? = null, val source_type: String,
    val original_source_id: Int? = null, val generation_method: String? = null,
    val transformation_history: List<Any?> = emptyList(), val created_at: String
)
data class ExportCreate(val file_format: String)
data class DataExport(
    val id: Int, val dataset_id: Int, val file_format: String, val export_location: String? = null,
    val status: String, val error_message: String? = null, val created_at: String,
    val completed_at: String? = null
)
data class ApiMessage(val message: String? = null)
