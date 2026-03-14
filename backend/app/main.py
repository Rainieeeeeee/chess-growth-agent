import io
import chess.pgn
import json

from fastapi import FastAPI, UploadFile, File, HTTPException
from app.db import engine, Base, SessionLocal
from app import models
from app.models import Game
from app.pgn_parser import parse_pgn_text
from app.chess_engine import evaluate_fen, evaluation_to_cp, get_best_move
from app.llm_prompt import build_chess_explanation_prompt
from app.llm_client import get_llm_client
from app.llm_features import build_explanation_features

Base.metadata.create_all(bind=engine)

app = FastAPI()

# ======================
# helper functions
# ======================

def detect_game_phase(turn_number: int) -> str:
    if turn_number <= 10:
        return "opening"
    elif turn_number <= 30:
        return "middlegame"
    else:
        return "endgame"


# ======================
# API routes
# ======================

@app.get("/")
def root():
    return {"message": "Chess Growth Agent running"}


@app.post("/upload")
async def upload_pgn(file: UploadFile = File(...)):
    if not file.filename.endswith(".pgn"):
        raise HTTPException(status_code=400, detail="Only .pgn files are supported")

    content = await file.read()
    pgn_text = content.decode("utf-8", errors="ignore")

    try:
        game_data = parse_pgn_text(pgn_text)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    db = SessionLocal()
    try:
        game = Game(
            event=game_data["event"],
            white=game_data["white"],
            black=game_data["black"],
            result=game_data["result"],
            pgn=game_data["pgn"],
        )
        db.add(game)
        db.commit()
        db.refresh(game)

        return {
            "message": "PGN uploaded successfully",
            "game_id": game.id,
            "event": game.event,
            "white": game.white,
            "black": game.black,
            "result": game.result,
        }
    finally:
        db.close()

@app.get("/games")
def get_games():
    db = SessionLocal()
    try:
        games = db.query(Game).all()

        result = []
        for g in games:
            result.append({
                "id": g.id,
                "event": g.event,
                "white": g.white,
                "black": g.black,
                "result": g.result
            })

        return result
    finally:
        db.close()


@app.get("/games/{game_id}")
def get_game(game_id: int):
    db = SessionLocal()
    try:
        game = db.query(Game).filter(Game.id == game_id).first()

        if game is None:
            raise HTTPException(status_code=404, detail="Game not found")

        return {
            "id": game.id,
            "event": game.event,
            "white": game.white,
            "black": game.black,
            "result": game.result,
            "pgn": game.pgn
        }

    finally:
        db.close()

@app.get("/analyze/{game_id}")
def analyze_game(game_id: int, player_name: str):
    db = SessionLocal()
    try:
        game = db.query(Game).filter(Game.id == game_id).first()

        if game is None:
            raise HTTPException(status_code=404, detail="Game not found")

        if player_name not in [game.white, game.black]:
            raise HTTPException(
                status_code=400,
                detail=f"player_name must be either '{game.white}' or '{game.black}'"
            )

        target_is_white = (player_name == game.white)

        pgn_io = io.StringIO(game.pgn)
        parsed_game = chess.pgn.read_game(pgn_io)

        if parsed_game is None:
            raise HTTPException(status_code=400, detail="Invalid PGN stored in database")

        board = parsed_game.board()

        records = []
        first_critical_mistake = None
        collapse_phase_start = None

        opening_filter_ply = 8
        lost_threshold_cp = 300

        move_index = 0

        for move in parsed_game.mainline_moves():
            move_index += 1

            current_player = game.white if move_index % 2 == 1 else game.black
            side = "white" if move_index % 2 == 1 else "black"
            turn_number = (move_index + 1) // 2

            if current_player != player_name:
                board.push(move)
                continue

            fen_before = board.fen()

            best_move_uci = get_best_move(fen_before)
            if best_move_uci is None:
                board.push(move)
                continue

            board_for_best = board.copy()
            best_move_obj = chess.Move.from_uci(best_move_uci)
            if best_move_obj not in board_for_best.legal_moves:
                board.push(move)
                continue

            board_for_best.push(best_move_obj)
            best_eval_cp = evaluation_to_cp(evaluate_fen(board_for_best.fen()))

            played_move_uci = move.uci()
            board.push(move)
            played_eval_cp = evaluation_to_cp(evaluate_fen(board.fen()))

            if target_is_white:
                centipawn_loss = best_eval_cp - played_eval_cp
                player_position_after = played_eval_cp
            else:
                centipawn_loss = played_eval_cp - best_eval_cp
                player_position_after = -played_eval_cp

            if centipawn_loss < 0:
                centipawn_loss = 0

            severity = None
            if move_index > opening_filter_ply:
                if centipawn_loss > 200:
                    severity = "blunder"
                elif centipawn_loss > 100:
                    severity = "mistake"
                elif centipawn_loss > 40:
                    severity = "inaccuracy"

            record = {
                "ply_number": move_index,
                "turn_number": turn_number,
                "side": side,
                "player": current_player,
                "played_move": played_move_uci,
                "best_move": best_move_uci,
                "best_eval_cp": best_eval_cp,
                "played_eval_cp": played_eval_cp,
                "centipawn_loss": centipawn_loss,
                "severity": severity
            }

            records.append(record)

            if first_critical_mistake is None and severity in ["mistake", "blunder"]:
                first_critical_mistake = record

            if player_position_after < -lost_threshold_cp and collapse_phase_start is None:
                collapse_phase_start = {
                    "ply_number": move_index,
                    "turn_number": turn_number,
                    "player": current_player,
                    "played_eval_cp": played_eval_cp
                }

        filtered_records = []
        for r in records:
            if collapse_phase_start is not None and r["ply_number"] >= collapse_phase_start["ply_number"]:
                break
            filtered_records.append(r)

        key_mistakes = [r for r in filtered_records if r["severity"] is not None]

        return {
            "game_id": game.id,
            "white": game.white,
            "black": game.black,
            "result": game.result,
            "player_filter": player_name,
            "move_count": move_index,
            "first_critical_mistake": first_critical_mistake,
            "key_mistakes": key_mistakes,
            "collapse_phase_start": collapse_phase_start
        }

    finally:
        db.close()



@app.get("/explain/{game_id}")
def explain_game(
    game_id: int,
    player_name: str,
    rating: int = 1900,
    age: int = 9
):
    analysis = analyze_game(game_id=game_id, player_name=player_name)

    first_mistake = analysis.get("first_critical_mistake")
    if first_mistake is None:
        return {
            "game_id": game_id,
            "player_name": player_name,
            "message": "没有找到需要解释的关键错误。"
        }

    features = build_explanation_features(
        first_mistake=first_mistake,
        rating=rating,
        age=age
    )

    prompt = build_chess_explanation_prompt(
        player_name=player_name,
        features=features
    )

    llm = get_llm_client()
    explanation = llm.generate(prompt)

    return {
        "game_id": game_id,
        "player_name": player_name,
        "critical_move": first_mistake,
        "summary": explanation
    }