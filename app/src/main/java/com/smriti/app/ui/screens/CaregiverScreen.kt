package com.smriti.app.ui.screens

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.LocationOn
import androidx.compose.material.icons.filled.Warning
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.smriti.app.data.model.PatientViewResponse

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun CaregiverScreen(
    patientData: PatientViewResponse?,
    linkedPatientUsername: String?,
    onBack: () -> Unit
) {
    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text("Caregiver Dashboard") },
                navigationIcon = {
                    IconButton(onClick = onBack) {
                        Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = "Back")
                    }
                }
            )
        }
    ) { padding ->
        LazyColumn(
            modifier = Modifier
                .fillMaxSize()
                .padding(padding)
                .padding(16.dp),
            verticalArrangement = Arrangement.spacedBy(16.dp)
        ) {
            item {
                Card(
                    colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.secondaryContainer),
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Column(modifier = Modifier.padding(16.dp)) {
                        Text(
                            text = "Linked Patient: ${linkedPatientUsername ?: "None"}",
                            fontSize = 18.sp,
                            fontWeight = FontWeight.Bold,
                            color = MaterialTheme.colorScheme.onSecondaryContainer
                        )
                    }
                }
            }

            patientData?.location?.let { loc ->
                item {
                    ElevatedCard(modifier = Modifier.fillMaxWidth()) {
                        Row(
                            modifier = Modifier.padding(16.dp),
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Icon(Icons.Default.LocationOn, contentDescription = null, tint = MaterialTheme.colorScheme.primary)
                            Spacer(modifier = Modifier.width(12.dp))
                            Column {
                                Text("Last Known Location", fontWeight = FontWeight.Bold)
                                Text("Lat: ${loc.lat}, Lng: ${loc.lng}")
                                Text("Recorded at: ${loc.at}", style = MaterialTheme.typography.bodySmall)
                            }
                        }
                    }
                }
            }

            if (!patientData?.alerts.isNullOrEmpty()) {
                item {
                    Text("Alerts", fontSize = 18.sp, fontWeight = FontWeight.Bold)
                }
                items(patientData?.alerts ?: emptyList()) { alert ->
                    OutlinedCard(modifier = Modifier.fillMaxWidth()) {
                        Row(
                            modifier = Modifier.padding(12.dp),
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Icon(Icons.Default.Warning, contentDescription = null, tint = MaterialTheme.colorScheme.error)
                            Spacer(modifier = Modifier.width(12.dp))
                            Column {
                                Text("Alert: ${alert.kind.uppercase()}", fontWeight = FontWeight.Bold, color = MaterialTheme.colorScheme.error)
                                Text("Time: ${alert.at}", style = MaterialTheme.typography.bodySmall)
                            }
                        }
                    }
                }
            }

            if (!patientData?.sessions.isNullOrEmpty()) {
                item {
                    Text("Recent Game Activity", fontSize = 18.sp, fontWeight = FontWeight.Bold)
                }
                items(patientData?.sessions ?: emptyList()) { session ->
                    ElevatedCard(modifier = Modifier.fillMaxWidth()) {
                        Column(modifier = Modifier.padding(12.dp)) {
                            Text("Game: ${session.game}", fontWeight = FontWeight.Bold)
                            Text("Accuracy: ${((session.accuracy ?: 0f) * 100).toInt()}%")
                            Text("Date: ${session.at}", style = MaterialTheme.typography.bodySmall)
                        }
                    }
                }
            }
        }
    }
}
