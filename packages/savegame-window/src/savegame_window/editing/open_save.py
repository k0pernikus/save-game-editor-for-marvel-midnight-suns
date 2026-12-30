from collections.abc import Mapping
from dataclasses import dataclass

from savegame_editor.containers.container_totals import container_totals
from savegame_editor.containers.regions import region_labels
from savegame_editor.containers.roster import roster_labels
from savegame_editor.decks.misplaced_modifications import misplaced_cards
from savegame_editor.decks.owned_decks import Deck, owned_decks
from savegame_editor.hero_stats.owned_stats import owned_stats
from savegame_editor.hero_stats.stat_rules import HeroStats
from savegame_editor.inventory.amounts import current_amounts
from savegame_editor.resources.catalogue import CONTAINERS, RESOURCES
from savegame_editor.resources.resource import ResourceName
from savegame_editor.save_file.save_codec import SaveFile, decode_save
from savegame_editor.save_folder.campaign_saves import CampaignSave
from savegame_window.editing.progress import Progress


@dataclass(frozen=True, slots=True)
class OpenSave:
    source: CampaignSave
    save: SaveFile
    recorded: Mapping[ResourceName, int]
    decks: tuple[Deck, ...]
    stats: tuple[HeroStats, ...]
    misplaced: int
    progress: Progress


def open_save(source: CampaignSave) -> OpenSave:
    save = decode_save(source.path.read_bytes())
    amounts = current_amounts(save.history)
    recorded = {
        resource.name: amounts[resource.asset].value
        for resource in RESOURCES
        if resource.asset in amounts
    }

    totals = container_totals(save.history)
    containers = {
        container.name: totals[container.asset] for container in CONTAINERS.resources
    }

    return OpenSave(
        source=source,
        save=save,
        recorded=recorded | containers,
        decks=owned_decks(save.history),
        stats=owned_stats(save.history),
        misplaced=len(misplaced_cards(save.history)),
        progress=Progress(
            heroes=roster_labels(save.history), regions=region_labels(save.history)
        ),
    )
