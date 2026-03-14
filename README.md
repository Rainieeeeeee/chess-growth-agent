# AI Chess Coaching System

An AI-powered chess coaching system that analyzes chess games using **Stockfish engine evaluation** and generates **human-readable training feedback** using **Large Language Models (LLMs)**.

The goal of this project is to transform raw chess engine analysis into structured coaching insights that help players and parents understand mistakes and improve training.

---

## System Architecture

```
PGN Game
↓
Stockfish Engine Analysis
↓
Critical Mistake Detection
↓
Structured Feature Extraction
↓
Prompt Engineering
↓
LLM Reasoning
↓
Human-readable Coaching Report
```

---

## Key Features

### Engine-based mistake detection

The system uses **Stockfish** to analyze chess games and automatically detect critical mistakes by measuring **centipawn loss** between the played move and the engine's best move.

---

### Structured feature extraction

Instead of sending raw PGN to the LLM, the system extracts structured features such as:

- Game phase (opening / middlegame / endgame)
- Mistake severity
- Centipawn loss
- Played move vs best move
- Player attributes (rating, age)
- Behavioral hints

This structured representation improves explanation quality and consistency.

---

### LLM-powered explanation

The system uses **OpenAI models** to convert engine analysis into a natural-language coaching report that includes:

- mistake explanation
- strategic concept
- behavioral pattern
- training suggestions

---

### Human-readable coaching report

The output is designed for **players and parents**, making engine analysis easier to understand.

Example output:

```
错误总结：
在开局阶段，玩家过早出动后，忽视了中心控制的重要性。

为什么这一步不好：
该走法没有加强中心控制，反而使局面变得被动。

可能的行为模式：
玩家可能倾向于选择看起来积极的走法，而没有优先考虑发展子力和控制中心。

训练建议：
优先发展子力并建立中心控制，再考虑主动进攻。
```

---

## Example API

```
GET /explain/{game_id}
```

Returns a coaching explanation for the most critical mistake in the game.

Example response:

```json
{
  "game_id": 2,
  "player_name": "Coeus0224",
  "summary": "Human-readable coaching explanation..."
}
```

---

## Tech Stack

- Python
- FastAPI
- Stockfish
- OpenAI API
- Prompt Engineering

---

## Project Pipeline

1. Parse PGN chess game  
2. Analyze positions using Stockfish  
3. Detect the most critical mistake using centipawn loss  
4. Extract structured features from engine analysis  
5. Construct prompts for the language model  
6. Generate coaching explanations using LLM reasoning  
7. Return human-readable training feedback  

---

## Future Improvements

Planned improvements include:

- Player pattern analysis across multiple games
- Machine learning based mistake clustering
- Personalized training recommendation system

---

## Motivation

While chess engines provide extremely strong evaluations, their outputs are difficult for most players to interpret.

This project bridges that gap by combining **engine-based analysis with LLM reasoning**, enabling explainable AI coaching for chess improvement.
