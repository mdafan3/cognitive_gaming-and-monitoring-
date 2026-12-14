package com.smriti.app.ui.theme

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color

val SagePrimary = Color(0xFF2E6B4E)
val SageOnPrimary = Color(0xFFFFFFFF)
val SageContainer = Color(0xFFD6F0E0)
val SageOnContainer = Color(0xFF0C2719)

val TerracottaSecondary = Color(0xFFB55D3C)
val TerracottaContainer = Color(0xFFFDE8E0)

val GardenBackgroundLight = Color(0xFFF7FAF8)
val GardenSurfaceLight = Color(0xFFFFFFFF)

val GardenBackgroundDark = Color(0xFF141E19)
val GardenSurfaceDark = Color(0xFF1E2B25)

private val LightColorScheme = lightColorScheme(
    primary = SagePrimary,
    onPrimary = SageOnPrimary,
    primaryContainer = SageContainer,
    onPrimaryContainer = SageOnContainer,
    secondary = TerracottaSecondary,
    secondaryContainer = TerracottaContainer,
    background = GardenBackgroundLight,
    surface = GardenSurfaceLight
)

private val DarkColorScheme = darkColorScheme(
    primary = SagePrimary,
    onPrimary = SageOnPrimary,
    primaryContainer = SageContainer,
    onPrimaryContainer = SageOnContainer,
    secondary = TerracottaSecondary,
    secondaryContainer = TerracottaContainer,
    background = GardenBackgroundDark,
    surface = GardenSurfaceDark
)

@Composable
fun SmritiTheme(
    darkTheme: Boolean = isSystemInDarkTheme(),
    content: @Composable () -> Unit
) {
    val colorScheme = if (darkTheme) DarkColorScheme else LightColorScheme
    MaterialTheme(
        colorScheme = colorScheme,
        content = content
    )
}
