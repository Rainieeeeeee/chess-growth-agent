from stockfish import Stockfish

STOCKFISH_PATH = "/opt/homebrew/bin/stockfish"

stockfish = Stockfish(path=STOCKFISH_PATH)
stockfish.set_depth(18)


def evaluate_fen(fen: str):
    stockfish.set_fen_position(fen)
    return stockfish.get_evaluation()


def evaluation_to_cp(evaluation: dict) -> int:
    if evaluation["type"] == "cp":
        return evaluation["value"]
    elif evaluation["type"] == "mate":
        value = evaluation["value"]
        return 10000 if value > 0 else -10000
    return 0


def get_best_move(fen: str):
    stockfish.set_fen_position(fen)
    return stockfish.get_best_move()
