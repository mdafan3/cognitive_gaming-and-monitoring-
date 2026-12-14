package com.smriti.app.data.repository

import com.smriti.app.data.api.SmritiApiService
import com.smriti.app.data.model.*
import okhttp3.OkHttpClient
import okhttp3.logging.HttpLoggingInterceptor
import retrofit2.Retrofit
import retrofit2.converter.gson.GsonConverterFactory
import java.util.concurrent.TimeUnit

class SmritiRepository(baseUrl: String = "http://10.0.2.2:5058") {

    private val api: SmritiApiService

    init {
        val logging = HttpLoggingInterceptor().apply {
            level = HttpLoggingInterceptor.Level.BODY
        }
        val client = OkHttpClient.Builder()
            .addInterceptor(logging)
            .connectTimeout(15, TimeUnit.SECONDS)
            .readTimeout(15, TimeUnit.SECONDS)
            .build()

        val retrofit = Retrofit.Builder()
            .baseUrl(baseUrl)
            .client(client)
            .addConverterFactory(GsonConverterFactory.create())
            .build()

        api = retrofit.create(SmritiApiService::class.java)
    }

    suspend fun login(username: String, password: String): Result<AuthResponse> {
        return try {
            val res = api.login(mapOf("username" to username, "password" to password))
            if (res.isSuccessful && res.body() != null) {
                Result.success(res.body()!!)
            } else {
                Result.failure(Exception("Login failed (${res.code()})"))
            }
        } catch (e: Exception) {
            Result.failure(e)
        }
    }

    suspend fun signup(
        username: String,
        password: String,
        role: String,
        name: String? = null,
        patientCode: String? = null
    ): Result<AuthResponse> {
        return try {
            val body = mutableMapOf<String, Any?>(
                "username" to username,
                "password" to password,
                "role" to role
            )
            if (!name.isNull_or_blank()) body["name"] = name
            if (!patientCode.isNull_or_blank()) body["patient_code"] = patientCode

            val res = api.signup(body)
            if (res.isSuccessful && res.body() != null) {
                Result.success(res.body()!!)
            } else {
                Result.failure(Exception("Signup failed (${res.code()})"))
            }
        } catch (e: Exception) {
            Result.failure(e)
        }
    }

    suspend fun createCaregiverInvite(token: String): Result<CaregiverInviteResponse> {
        return try {
            val res = api.createCaregiverInvite("Bearer $token")
            if (res.isSuccessful && res.body() != null) {
                Result.success(res.body()!!)
            } else {
                Result.failure(Exception("Failed to generate code"))
            }
        } catch (e: Exception) {
            Result.failure(e)
        }
    }

    suspend fun syncData(token: String, payload: SyncRequest): Result<Boolean> {
        return try {
            val res = api.syncData("Bearer $token", payload)
            if (res.isSuccessful) {
                Result.success(true)
            } else {
                Result.failure(Exception("Sync failed"))
            }
        } catch (e: Exception) {
            Result.failure(e)
        }
    }

    suspend fun getPatientView(token: String, username: String): Result<PatientViewResponse> {
        return try {
            val res = api.getPatientView("Bearer $token", username)
            if (res.isSuccessful && res.body() != null) {
                Result.success(res.body()!!)
            } else {
                Result.failure(Exception("Failed to fetch patient data"))
            }
        } catch (e: Exception) {
            Result.failure(e)
        }
    }

    suspend fun getDoctors(): Result<List<DoctorInfo>> {
        return try {
            val res = api.getDoctors()
            if (res.isSuccessful && res.body() != null) {
                Result.success(res.body()!!)
            } else {
                Result.failure(Exception("Failed to load doctors"))
            }
        } catch (e: Exception) {
            Result.failure(e)
        }
    }
}

private fun String?.isNull_or_blank(): Boolean = this == null || this.trim().isEmpty()
