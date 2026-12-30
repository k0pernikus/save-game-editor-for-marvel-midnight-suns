import json
from collections.abc import Mapping
from dataclasses import dataclass
from functools import cache
from importlib.resources import files
from typing import Literal, TypeIs, get_args

from savegame_editor.containers.kits import HeroName
from savegame_editor.inventory.object_table import InventoryError

CardKind = Literal["Attack", "Skill", "Heroic"]
CARD_KINDS: tuple[CardKind, ...] = get_args(CardKind)
CardSide = Literal["Light", "Dark", "Neither"]
CARD_SIDES: tuple[CardSide, ...] = get_args(CardSide)
LEGENDARY = 3


@dataclass(frozen=True, slots=True)
class CardEffect:
    text: str
    heroism_cost: int
    heroism_gain: int


WITHOUT_EFFECT = CardEffect(text="", heroism_cost=0, heroism_gain=0)


@dataclass(frozen=True, slots=True)
class Modification:
    title: str
    path: str
    effect: CardEffect = WITHOUT_EFFECT


@dataclass(frozen=True, slots=True)
class Card:
    title: str
    hero: HeroName
    kind: CardKind
    side: CardSide
    rarity: int
    is_in_coils: bool
    ability: str
    gear: str
    bonus: str
    upgrade: tuple[str, ...]
    modifications: tuple[Modification, ...]
    plain: CardEffect
    upgraded: CardEffect

    @property
    def is_legendary(self) -> bool:
        return self.rarity == LEGENDARY


def _is_kind(text: str) -> TypeIs[CardKind]:
    return text in CARD_KINDS


def _is_side(text: str) -> TypeIs[CardSide]:
    return text in CARD_SIDES


def _effect(entry: object) -> CardEffect:
    match entry:
        case {
            "text": str(text),
            "heroism_cost": int(cost),
            "heroism_gain": int(gain),
        }:
            return CardEffect(text=text, heroism_cost=cost, heroism_gain=gain)
        case _:
            raise InventoryError("the card list has a damaged effect")


def _modification(entry: object) -> Modification:
    match entry:
        case {"title": str(title), "path": str(path), "effect": effect}:
            return Modification(title=title, path=path, effect=_effect(effect))
        case _:
            raise InventoryError("the card list has a damaged modification")


def _card(entry: object, modifications: Mapping[str, Modification]) -> Card:
    match entry:
        case {
            "title": str(title),
            "hero": str(hero),
            "kind": str(kind),
            "side": str(side),
            "rarity": int(rarity),
            "in_coils": bool(is_in_coils),
            "ability": str(ability),
            "gear": str(gear),
            "bonus": str(bonus),
            "upgrade": list(upgrade),
            "modifications": list(fitting),
            "plain": plain,
            "upgraded": upgraded,
        } if _is_kind(kind) and _is_side(side):
            return Card(
                title=title,
                hero=HeroName(hero),
                kind=kind,
                side=side,
                rarity=rarity,
                is_in_coils=is_in_coils,
                ability=ability,
                gear=gear,
                bonus=bonus,
                upgrade=tuple(upgrade),
                modifications=tuple(modifications[name] for name in fitting),
                plain=_effect(plain),
                upgraded=_effect(upgraded),
            )
        case _:
            raise InventoryError("the card list has a damaged card")


@cache
def read_cards() -> tuple[Card, ...]:
    source = files("savegame_editor.decks") / "examples" / "cards.json"
    match json.loads(source.read_text(encoding="utf-8")):
        case {"modifications": dict(entries), "cards": list(cards)}:
            modifications = {
                name: _modification(entry) for name, entry in entries.items()
            }

            return tuple(_card(entry, modifications) for entry in cards)
        case _:
            raise InventoryError("the card list of the editor is damaged")
