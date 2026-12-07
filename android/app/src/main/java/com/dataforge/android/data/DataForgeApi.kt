package com.dataforge.android.data

import okhttp3.ResponseBody
import retrofit2.http.*

interface DataForgeApi {
    @GET("auth/me") suspend fun me(): User
    @POST("auth/logout") suspend fun logout(): ApiMessage
    @POST("auth/mobile/exchange") suspend fun exchangeMobileCode(@Body body: MobileCodeExchange): MobileTokenResponse
    @POST("auth/mobile/refresh") suspend fun refreshMobileToken(@Body body: MobileRefreshRequest): MobileTokenResponse
    @POST("auth/mobile/logout") suspend fun logoutMobile(@Body body: MobileLogoutRequest): ApiMessage
    @GET("dashboard/stats") suspend fun dashboardStats(): DashboardStats

    @GET("projects") suspend fun projects(
        @Query("status") status: String? = null,
        @Query("limit") limit: Int = 50, @Query("offset") offset: Int = 0
    ): List<Project>
    @POST("projects") suspend fun createProject(@Body body: ProjectCreate): Project
    @GET("projects/{id}") suspend fun project(@Path("id") id: Int): Project
    @PATCH("projects/{id}") suspend fun updateProject(
        @Path("id") id: Int, @Body changes: Map<String, @JvmSuppressWildcards Any?>
    ): Project
    @DELETE("projects/{id}") suspend fun deleteProject(@Path("id") id: Int)

    @GET("requests") suspend fun requests(
        @Query("project_id") projectId: Int? = null, @Query("status") status: String? = null,
        @Query("limit") limit: Int = 50, @Query("offset") offset: Int = 0
    ): List<DatasetRequest>
    @POST("requests") suspend fun createRequest(@Body body: DatasetRequestCreate): DatasetRequest
    @GET("requests/{id}") suspend fun request(@Path("id") id: Int): DatasetRequest
    @GET("requests/{id}/status") suspend fun requestStatus(@Path("id") id: Int): RequestStatus
    @POST("requests/{id}/run") suspend fun runRequest(@Path("id") id: Int): DatasetRequest
    @POST("requests/{id}/cancel") suspend fun cancelRequest(@Path("id") id: Int): DatasetRequest
    @GET("requests/{id}/stages") suspend fun requestStages(@Path("id") id: Int): List<PipelineStage>
    @GET("requests/{id}/summary") suspend fun requestSummary(@Path("id") id: Int): Map<String, Any?>

    @GET("discovery/sources") suspend fun discoverySources(
        @Query("domain") domain: String? = null, @Query("search") search: String? = null,
        @Query("limit") limit: Int = 50, @Query("offset") offset: Int = 0
    ): List<DiscoverySource>

    @GET("datasets") suspend fun datasets(
        @Query("project_id") projectId: Int? = null, @Query("request_id") requestId: Int? = null,
        @Query("limit") limit: Int = 50, @Query("offset") offset: Int = 0
    ): List<Dataset>
    @GET("datasets/{id}") suspend fun dataset(@Path("id") id: Int): Dataset
    @GET("datasets/{id}/quality") suspend fun quality(@Path("id") id: Int): QualityReport
    @GET("datasets/{id}/lineage") suspend fun lineage(@Path("id") id: Int): List<Lineage>
    @GET("analytics/datasets/{id}/profile") suspend fun profile(@Path("id") id: Int): Map<String, Any?>
    @GET("analytics/compare") suspend fun compare(
        @Query("left_id") leftId: Int, @Query("right_id") rightId: Int
    ): Map<String, Any?>

    @POST("datasets/{id}/exports") suspend fun createExport(
        @Path("id") id: Int, @Body body: ExportCreate
    ): DataExport
    @GET("datasets/{id}/exports") suspend fun exports(@Path("id") id: Int): List<DataExport>
    @GET("exports/{id}") suspend fun export(@Path("id") id: Int): DataExport
    @Streaming
    @GET("exports/{id}/download")
    suspend fun downloadExport(@Path("id") id: Int): ResponseBody
}
