from savegame_editor.hero_stats.stat_rules import balance_side


def balance_text(value: int) -> str:
    if value == 0:
        return "Balanced"

    leaning = f"{'Light' if value > 0 else 'Dark'} {abs(value)}"
    if balance_side(value) == "Balanced":
        return f"Balanced, {leaning}"

    return leaning
