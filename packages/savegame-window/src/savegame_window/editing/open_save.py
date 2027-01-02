from collections.abc import Mapping
from dataclasses import dataclass

from savegame_editor.battle.battle_hand import BattleHand
from savegame_editor.battle.current_battle import current_battle
from savegame_editor.combat_items.equipment import WantedEquipment, owned_equipment
from savegame_editor.combat_items.owned_items import item_amounts
from savegame_editor.containers.container_totals import container_totals
from savegame_editor.containers.regions import region_labels
from savegame_editor.decks.owned_decks import Deck, owned_decks
from savegame_editor.hero_stats.owned_stats import owned_stats
from savegame_editor.hero_stats.stat_rules import HeroStats
from savegame_editor.inventory.amounts import current_amounts
from savegame_editor.paintings.gallery import WantedGallery
from savegame_editor.paintings.hung_frames import owned_gallery
from savegame_editor.resources.catalogue import COMBAT_ITEMS, CONTAINERS, RESOURCES
from savegame_editor.resources.resource import ResourceName
from savegame_editor.room_upgrades.built_upgrades import owned_upgrades
from savegame_editor.room_upgrades.wanted_upgrades import WantedUpgrades
from savegame_editor.save_file.save_codec import SaveFile, unpacked_save
from savegame_editor.save_folder.campaign_saves import CampaignSave
from savegame_editor.wardrobe.wanted_wardrobe import WantedWardrobe
from savegame_editor.wardrobe.worn_clothes import owned_wardrobe
from savegame_window.editing.checksum_helper import checked_beside
from savegame_window.editing.progress import Progress


@dataclass(frozen=True, slots=True)
class OpenSave:
    source: CampaignSave
    save: SaveFile
    recorded: Mapping[ResourceName, int]
    carried: Mapping[ResourceName, int]
    decks: tuple[Deck, ...]
    stats: tuple[HeroStats, ...]
    gallery: WantedGallery
    upgrades: WantedUpgrades
    wardrobe: WantedWardrobe
    hand: BattleHand
    equipment: WantedEquipment
    progress: Progress


def open_save(source: CampaignSave) -> OpenSave:
    content = source.path.read_bytes()
    check = checked_beside(content)
    try:
        return _read_save(source, unpacked_save(content))
    finally:
        check.result()


def _read_save(source: CampaignSave, save: SaveFile) -> OpenSave:
    amounts = current_amounts(save.history)
    recorded = {
        resource.name: amounts[resource.asset].value
        for resource in RESOURCES
        if resource.asset in amounts
    }

    items = item_amounts(save.history)
    stored = {
        item.name: items.stored.get(item.asset, 0)
        for item in COMBAT_ITEMS.resources
        if item.asset in items.found
    }
    totals = container_totals(save.history)
    containers = {
        container.name: totals[container.asset] for container in CONTAINERS.resources
    }

    return OpenSave(
        source=source,
        save=save,
        recorded=recorded | stored | containers,
        carried={
            item.name: items.carried[item.asset]
            for item in COMBAT_ITEMS.resources
            if item.asset in items.carried
        },
        decks=owned_decks(save.history),
        stats=owned_stats(save.history),
        gallery=owned_gallery(save.history),
        upgrades=owned_upgrades(save.history),
        wardrobe=owned_wardrobe(save.history),
        hand=current_battle(save.history),
        equipment=owned_equipment(save.history),
        progress=Progress(regions=region_labels(save.history)),
    )
