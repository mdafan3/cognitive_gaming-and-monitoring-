package com.smriti.app.data.model

import com.google.gson.annotations.SerializedName

data class AuthResponse(
    val token: String? = null,
    val role: String? = null,
    val name: String? = null,
    @SerializedName("patient_username") val patientUsername: String? = null,
    val error: String? = null,
    val ok: Boolean? = null
)

data class CaregiverInviteResponse(
    val code: String? = null,
    @SerializedName("expires_minutes") val expiresMinutes: Int? = null,
    val error: String? = null
)

data class SyncRequest(
    val profile: ProfilePayload? = null,
    val meds: List<MedicinePayload>? = emptyList(),
    val appts: List<AppointmentPayload>? = emptyList(),
    val logs: List<GameLogPayload>? = emptyList(),
    val loc: LocationPayload? = null,
    val alert: AlertPayload? = null
)

data class ProfilePayload(
    val name: String? = null,
    val age: Any? = null,
    val home: String? = null,
    val ecn: String? = null,
    val ecp: String? = null,
    val cond: String? = null
)

data class MedicinePayload(
    val name: String,
    val dose: String? = null,
    val time: String? = null
)

data class AppointmentPayload(
    val doc: String? = null,
    val spec: String? = null,
    val date: String? = null,
    val time: String? = null
)

data class GameLogPayload(
    val g: String,
    val t: Long,
    val acc: Float? = null,
    val rt: Int? = null,
    val span: Int? = null,
    val lvl: Int? = null,
    val dur: Int? = null,
    val note: String? = null
)

data class LocationPayload(
    val lat: Double,
    val lng: Double,
    val t: Long
)

data class AlertPayload(
    val type: String,
    val t: Long
)

data class PatientViewResponse(
    val location: PatientLocation? = null,
    val sessions: List<PatientSession>? = emptyList(),
    val alerts: List<PatientAlert>? = emptyList(),
    val error: String? = null
)

data class PatientLocation(
    val lat: Double,
    val lng: Double,
    val at: String
)

data class PatientSession(
    val game: String,
    val at: String,
    val accuracy: Float? = null,
    @SerializedName("reaction_ms") val reactionMs: Int? = null,
    val span: Int? = null
)

data class PatientAlert(
    val kind: String,
    val at: String
)

data class DoctorInfo(
    val name: String,
    val specialization: String,
    val city: String,
    val phone: String
)
