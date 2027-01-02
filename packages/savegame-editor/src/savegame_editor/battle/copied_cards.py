from savegame_editor.containers.kits import ObjectId
from savegame_editor.decks.card_catalogue import read_cards
from savegame_editor.decks.owned_decks import NO_MODIFICATION, OwnedCard

NO_HERO_CARD = sentinel("NO_HERO_CARD")


def copied_card(
    number: ObjectId, ability: str, *, level: int
) -> OwnedCard | NO_HERO_CARD:
    for card in read_cards():
        if card.ability == ability:
            return OwnedCard(
                object_id=number,
                card=card,
                template=card.gear,
                is_upgraded=level > 0,
                modification=NO_MODIFICATION,
            )

    return NO_HERO_CARD
