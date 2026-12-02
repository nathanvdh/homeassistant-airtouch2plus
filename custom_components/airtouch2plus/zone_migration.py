"""Move zones from their own devices onto the aircon device (#11).

Before v0.5.1 each zone was its own device, with the room set as that
device's area. Zone entities now sit on the aircon device, so without this
step they would take the aircon's area (Whole House) and lose their rooms.

For each zone: copy the old device's area onto the zone's entities (unless
they already have one of their own), then remove the old device once no
entities are left on it. Safe to run on every start: it does nothing once
the old devices are gone.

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
    for group_id in group_ids:
        old = device_registry.async_get_device(
            identifiers={(DOMAIN, f"at2plus_group_{group_id}")}
        )
        if old is None:
            continue

        if old.area_id is not None:
            for domain, unique_id in (
                ("fan", f"at2plus_group_{group_id}"),
                ("sensor", f"at2plus_group_{group_id}_damper"),
            ):
                entity_id = entity_registry.async_get_entity_id(domain, DOMAIN, unique_id)
                entry = entity_registry.async_get(entity_id) if entity_id else None
                if entry is not None and entry.area_id is None:
                    entity_registry.async_update_entity(entity_id, area_id=old.area_id)

        if not entries_for_device(entity_registry, old.id, include_disabled_entities=True):
            device_registry.async_remove_device(old.id)
