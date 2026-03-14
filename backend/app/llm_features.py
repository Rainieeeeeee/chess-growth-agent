def detect_game_phase(turn_number: int) -> str:
    if turn_number <= 10:
        return "opening"
    elif turn_number <= 30:
        return "middlegame"
    return "endgame"


def infer_behavior_hint(age: int, rating: int, phase: str, played_move: str) -> str:
    hints = []

    if age <= 10:
        hints.append("may act quickly and prefer immediately active-looking moves")
    elif age <= 14:
        hints.append("may focus on visible threats before fully checking positional risks")

    if rating >= 1800:
        hints.append("already has strong tactical ability but may still over-prioritize initiative")
    else:
        hints.append("may still be consolidating opening principles and calculation habits")

    if phase == "opening":
        hints.append("may choose queen activity or direct pressure before resolving development and center control")

    if played_move.lower().startswith("q") or played_move[0] in "abcdefgh":
        # keep this generic; move parser is simple here
        hints.append("may prefer active moves before completing the most urgent positional task")

    return "; ".join(hints)


def infer_mistake_type(phase: str, played_move: str, best_move: str) -> str:
    played_lower = played_move.lower()
    best_lower = best_move.lower()

    if phase == "opening":
        if played_lower.startswith("q") or played_lower[0] in "abcdefgh":
            return "opening decision / center control"
        return "opening development issue"

    if played_lower.startswith("k"):
        return "king safety / defensive accuracy"

    if played_lower.startswith("q") and not best_lower.startswith("q"):
        return "premature queen activity"

    return "strategic decision error"


def build_explanation_features(first_mistake: dict, rating: int, age: int) -> dict:
    phase = detect_game_phase(first_mistake["turn_number"])
    mistake_type = infer_mistake_type(
        phase=phase,
        played_move=first_mistake["played_move"],
        best_move=first_mistake["best_move"]
    )
    behavior_hint = infer_behavior_hint(
        age=age,
        rating=rating,
        phase=phase,
        played_move=first_mistake["played_move"]
    )

    return {
        "turn_number": first_mistake["turn_number"],
        "side": first_mistake["side"],
        "game_phase": phase,
        "mistake_severity": first_mistake["severity"],
        "mistake_type": mistake_type,
        "played_move": first_mistake["played_move"],
        "best_move": first_mistake["best_move"],
        "centipawn_loss": first_mistake["centipawn_loss"],
        "rating": rating,
        "age": age,
        "behavior_hint": behavior_hint
    }