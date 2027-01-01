from savegame_editor.decks.owned_decks import NO_MODIFICATION, OwnedCard


def _heroism(held: OwnedCard) -> str:
    return f"Heroism cost: {held.heroism_cost}, Heroism gain: {held.heroism_gain}"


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
            held.effect.text,
            _heroism(held),
            *_modification(held),
        ]
    )
