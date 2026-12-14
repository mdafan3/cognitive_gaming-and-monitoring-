package com.smriti.app.ui.screens

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.grid.GridCells
import androidx.compose.foundation.lazy.grid.LazyVerticalGrid
import androidx.compose.foundation.lazy.grid.items
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp

data class GameItem(
    val id: String,
    val title: String,
    val subtitle: String,
    val icon: ImageVector
)

val gameList = listOf(
    GameItem("match", "Card Match", "Flip cards to find matching pairs", Icons.Default.GridOn),
    GameItem("react", "Quick Tap", "Tap targets quickly as they appear", Icons.Default.TouchApp),
    GameItem("word", "Name It", "Identify category words from clues", Icons.Default.Abc),
    GameItem("path", "Pattern Path", "Memorize grid patterns", Icons.Default.Route),
    GameItem("recall", "Sequence Recall", "Remember sequence of colors", Icons.Default.FormatListNumbered),
    GameItem("spot", "Find Category", "Spot odd item in the list", Icons.Default.Search)
)

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun GamesScreen(
    onBack: () -> Unit
) {
    var selectedGame by remember { mutableStateOf<GameItem?>(null) }
    var gameScore by remember { mutableStateOf(0) }
    var isPlaying by remember { mutableStateOf(false) }

    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text(selectedGame?.title ?: "Cognitive Games") },
                navigationIcon = {
                    IconButton(onClick = {
                        if (isPlaying) {
                            isPlaying = false
                            selectedGame = null
                        } else {
                            onBack()
                        }
                    }) {
                        Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = "Back")
                    }
                }
            )
        }
    ) { padding ->
        if (!isPlaying || selectedGame == null) {
            LazyVerticalGrid(
                columns = GridCells.Fixed(2),
                modifier = Modifier
                    .fillMaxSize()
                    .padding(padding)
                    .padding(16.dp),
                horizontalArrangement = Arrangement.spacedBy(12.dp),
                verticalArrangement = Arrangement.spacedBy(12.dp)
            ) {
                items(gameList) { game ->
                    ElevatedCard(
                        onClick = {
                            selectedGame = game
                            gameScore = 0
                            isPlaying = true
                        },
                        modifier = Modifier.fillMaxWidth().height(140.dp)
                    ) {
                        Column(
                            modifier = Modifier
                                .fillMaxSize()
                                .padding(12.dp),
                            verticalArrangement = Arrangement.Center,
                            horizontalAlignment = Alignment.CenterHorizontally
                        ) {
                            Icon(
                                game.icon,
                                contentDescription = null,
                                tint = MaterialTheme.colorScheme.primary,
                                modifier = Modifier.size(36.dp)
                            )
                            Spacer(modifier = Modifier.height(8.dp))
                            Text(game.title, fontWeight = FontWeight.Bold, fontSize = 16.sp)
                            Text(
                                game.subtitle,
                                style = MaterialTheme.typography.bodySmall,
                                maxLines = 2
                            )
                        }
                    }
                }
            }
        } else {
            Column(
                modifier = Modifier
                    .fillMaxSize()
                    .padding(padding)
                    .padding(24.dp),
                horizontalAlignment = Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.Center
            ) {
                Icon(
                    selectedGame!!.icon,
                    contentDescription = null,
                    tint = MaterialTheme.colorScheme.primary,
                    modifier = Modifier.size(72.dp)
                )
                Spacer(modifier = Modifier.height(16.dp))
                Text(selectedGame!!.title, fontSize = 24.sp, fontWeight = FontWeight.Bold)
                Spacer(modifier = Modifier.height(8.dp))
                Text("Score: $gameScore", fontSize = 20.sp, color = MaterialTheme.colorScheme.secondary)
                Spacer(modifier = Modifier.height(32.dp))

                Button(
                    onClick = { gameScore += 10 },
                    modifier = Modifier.fillMaxWidth(0.6f).height(50.dp)
                ) {
                    Text("Tap to Play!")
                }

                Spacer(modifier = Modifier.height(16.dp))
                OutlinedButton(
                    onClick = {
                        isPlaying = false
                        selectedGame = null
                    }
                ) {
                    Text("Finish Game")
                }
            }
        }
    }
}
