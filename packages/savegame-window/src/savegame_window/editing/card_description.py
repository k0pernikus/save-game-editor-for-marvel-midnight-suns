from savegame_editor.decks.card_catalogue import CardEffect
from savegame_editor.decks.owned_decks import NO_MODIFICATION, OwnedCard


def _effect(held: OwnedCard) -> CardEffect:
    if held.is_upgraded:
        return held.card.upgraded

    return held.card.plain


def _heroism(held: OwnedCard) -> str:
    effect = _effect(held)
    change = held.modification.effect
    cost = max(effect.heroism_cost + change.heroism_cost, 0)
    gain = max(effect.heroism_gain + change.heroism_gain, 0)

    return f"Heroism cost: {cost}, Heroism gain: {gain}"


def _modification(held: OwnedCard) -> list[str]:
    if held.modification == NO_MODIFICATION:
        return []

    effect = held.modification.effect.text or held.modification.title

    return [
        f"Modification: {effect}",
    ]


def card_description(held: OwnedCard) -> str:
    return "\n".join(
        [
            _effect(held).text,
            _heroism(held),
            *_modification(held),
        ]
    )
