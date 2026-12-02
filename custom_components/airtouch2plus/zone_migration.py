"""Move zones from their own devices onto the aircon device (#11).

Before v0.5.1 each zone was its own device, with the room set as that
device's area. Zone entities now sit on the aircon device, so without this
step they would take the aircon's area (Whole House) and lose their rooms.

For each zone: copy the old device's area onto the zone's entities (unless
they already have one of their own), then remove the old device once no
entities are left on it. The damper slider (v0.5.2) takes its zone's area,
and the v0.5.1 damper sensor it replaces is removed. Safe to run on every
start: it does nothing once that is done.

Registries are passed in, so this module needs no Home Assistant import and
can be tested with fakes.
"""
from __future__ import annotations

from collections.abc import Callable, Iterable
from typing import Any

from .const import DOMAIN


def migrate_zone_devices(
    device_registry: Any,
    entity_registry: Any,
    entries_for_device: Callable[..., list],
    group_ids: Iterable[int],
) -> None:
    def entry_for(domain: str, unique_id: str):
        entity_id = entity_registry.async_get_entity_id(domain, DOMAIN, unique_id)
        return entity_registry.async_get(entity_id) if entity_id else None

    def give_area(entry, area_id) -> None:
        if entry is not None and entry.area_id is None and area_id is not None:
            entity_registry.async_update_entity(entry.entity_id, area_id=area_id)

    for group_id in group_ids:
        zone = f"at2plus_group_{group_id}"
        damper = f"{zone}_damper"

        # v0.5.1 had a read-only damper sensor; the slider replaces it.
        old_sensor = entry_for("sensor", damper)
        if old_sensor is not None:
            entity_registry.async_remove(old_sensor.entity_id)

        old = device_registry.async_get_device(identifiers={(DOMAIN, zone)})
        if old is not None:
            give_area(entry_for("fan", zone), old.area_id)
            give_area(entry_for("number", damper), old.area_id)
            if not entries_for_device(entity_registry, old.id, include_disabled_entities=True):
                device_registry.async_remove_device(old.id)

        # The slider sits in the same room as its zone.
        fan = entry_for("fan", zone)
        give_area(entry_for("number", damper), fan.area_id if fan else None)
