package com.smriti.app.data.api

import com.smriti.app.data.model.*
import retrofit2.Response
import retrofit2.http.*

interface SmritiApiService {

    @POST("/api/signup")
    suspend fun signup(
        @Body body: Map<String, Any?>
    ): Response<AuthResponse>

    @POST("/api/login")
    suspend fun login(
        @Body body: Map<String, String>
    ): Response<AuthResponse>

    @POST("/api/caregiver-invite")
    suspend fun createCaregiverInvite(
        @Header("Authorization") token: String
    ): Response<CaregiverInviteResponse>

    @POST("/api/caregiver-link")
    suspend fun linkCaregiver(
        @Header("Authorization") token: String,
        @Body body: Map<String, String>
    ): Response<AuthResponse>

    @POST("/api/sync")
    suspend fun syncData(
        @Header("Authorization") token: String,
        @Body payload: SyncRequest
    ): Response<Map<String, Boolean>>

    @GET("/api/patient/{username}")
    suspend fun getPatientView(
        @Header("Authorization") token: String,
        @Path("username") username: String
    ): Response<PatientViewResponse>

    @GET("/api/doctors")
    suspend fun getDoctors(): Response<List<DoctorInfo>>
}
