package com.dataforge.android.data

class DataForgeRepository(private val api: DataForgeApi = ApiClient.api) {
    suspend fun currentUser() = api.me()
    suspend fun exchangeMobileCode(code: String, verifier: String) =
        api.exchangeMobileCode(MobileCodeExchange(code, verifier))
    suspend fun logout() {
        val refreshToken = TokenStore.refreshToken()
        try {
            if (refreshToken != null) api.logoutMobile(MobileLogoutRequest(refreshToken))
        } finally {
            TokenStore.clearTokens()
            TokenStore.clearPendingAuth()
        }
    }
    suspend fun dashboard() = api.dashboardStats()

    suspend fun projects() = api.projects()
    suspend fun project(id: Int) = api.project(id)
    suspend fun createProject(name: String, description: String?) =
        api.createProject(ProjectCreate(name.trim(), description?.trim()?.ifBlank { null }))
    suspend fun updateProject(id: Int, name: String, description: String?, status: String) =
        api.updateProject(id, mapOf("name" to name, "description" to description, "status" to status))
    suspend fun deleteProject(id: Int) = api.deleteProject(id)

    suspend fun requests(projectId: Int? = null) = api.requests(projectId = projectId)
    suspend fun createRequest(body: DatasetRequestCreate) = api.createRequest(body)
    suspend fun runRequest(id: Int) = api.runRequest(id)
    suspend fun cancelRequest(id: Int) = api.cancelRequest(id)
    suspend fun requestStatus(id: Int) = api.requestStatus(id)
    suspend fun requestStages(id: Int) = api.requestStages(id)
    suspend fun requestSummary(id: Int) = api.requestSummary(id)

    suspend fun discovery(domain: String? = null, search: String? = null) =
        api.discoverySources(domain, search)

    suspend fun datasets(projectId: Int? = null) = api.datasets(projectId = projectId)
    suspend fun dataset(id: Int) = api.dataset(id)
    suspend fun quality(id: Int) = api.quality(id)
    suspend fun lineage(id: Int) = api.lineage(id)
    suspend fun profile(id: Int) = api.profile(id)
    suspend fun compare(leftId: Int, rightId: Int) = api.compare(leftId, rightId)

    suspend fun createExport(datasetId: Int, format: String) =
        api.createExport(datasetId, ExportCreate(format))
    suspend fun exports(datasetId: Int) = api.exports(datasetId)
    suspend fun export(id: Int) = api.export(id)
    suspend fun downloadExport(id: Int) = api.downloadExport(id)
}
