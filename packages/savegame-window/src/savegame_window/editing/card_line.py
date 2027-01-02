from savegame_editor.battle.battle_hand import BattleCard
from savegame_editor.battle.special_cards import SpecialCard
from savegame_editor.decks.card_catalogue import CardEffect


def _line(title: str, cost: str, gain: str, effect: str) -> str:
    return f"{title}, Heroism cost {cost}, gain {gain}: {effect}"


def card_line(title: str, effect: CardEffect) -> str:
    return _line(title, str(effect.heroism_cost), str(effect.heroism_gain), effect.text)


def battle_card_line(card: BattleCard) -> str:
    return _line(card.title, card.heroism_cost, card.heroism_gain, card.effect)


def special_card_line(card: SpecialCard) -> str:
    title = f"{card.title} ({card.owner})"

    return _line(title, card.heroism_cost, card.heroism_gain, card.effect)
