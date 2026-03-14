import io
import chess.pgn

def parse_pgn_text(pgn_text:str) -> dict:
    pgn_io = io.StringIO(pgn_text)
    game = chess.pgn.read_game(pgn_io)

    if game is None:
        raise ValueError("Invalid PGN file")

    return {
        "event": game.headers.get("Event", ""),
        "white": game.headers.get("White", ""),
        "black": game.headers.get("Black", ""),
        "result": game.headers.get("Result", ""),
        "pgn": pgn_text,
    }