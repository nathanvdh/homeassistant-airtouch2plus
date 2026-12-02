"""Number platform for the AirTouch 2+ integration (zone damper sliders)."""
from __future__ import annotations

from airtouch2.at2plus import At2PlusClient, At2PlusGroup

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Add a damper slider for every zone."""
    client: At2PlusClient = hass.data[DOMAIN][config_entry.entry_id]
    async_add_entities(
        AirTouch2PlusZoneDamper(group) for group in client.groups_by_id.values()
    )


class AirTouch2PlusZoneDamper(NumberEntity):
    """A zone's damper setting, 0-100% in the console's 5% steps (#11).

    Shows the setting even while the zone is off, as the controller keeps it
    and uses it when the zone turns back on.
    """

    _attr_should_poll = False
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_native_min_value = 0
    _attr_native_max_value = 100
    _attr_native_step = 5
    _attr_mode = NumberMode.SLIDER
    _attr_icon = "mdi:valve"

    def __init__(self, group: At2PlusGroup) -> None:
        self._group = group
        self._ac_id = next(iter(group._client.aircons_by_id))
        self._attr_unique_id = f"at2plus_group_{group.status.id}_damper"

    @property
    def name(self) -> str:
        zone = self._group.name if self._group.name is not None else f"Group {self._group.status.id}"
        return f"{zone} Damper"

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(identifiers={(DOMAIN, f"at2plus_ac_{self._ac_id}")})

    @property
    def native_value(self) -> int:
        return self._group.status.damp

    @property
    def available(self) -> bool:
        return self._group._client.connected

    async def async_set_native_value(self, value: float) -> None:
        await self._group.set_damp(int(value))

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self._group.add_callback(self.async_write_ha_state))
        self.async_on_remove(
            self._group._client.add_connection_callback(self.async_write_ha_state)
        )
