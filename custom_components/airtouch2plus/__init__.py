"""The airtouch2 integration."""
from __future__ import annotations

# Use the airtouch2 library bundled in this integration (no pip/git needed at
# install time). This must run before importing airtouch2.
import logging
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

from airtouch2.at2plus import At2PlusClient

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers import device_registry as dr, entity_registry as er

from .const import DOMAIN
from .zone_migration import migrate_zone_devices

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [Platform.BINARY_SENSOR, Platform.CLIMATE, Platform.FAN, Platform.NUMBER, Platform.SELECT, Platform.SENSOR]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up airtouch2 from a config entry."""

    hass.data.setdefault(DOMAIN, {})
    client = At2PlusClient(entry.data[CONF_HOST])
    try:
        if not await client.connect():
            raise ConfigEntryNotReady(
                f"Airtouch2+ client failed to connect to {entry.data[CONF_HOST]}")
        client.run()
        await client.wait_for_ac()
        if not client.aircons_by_id:
            raise ConfigEntryNotReady("No AC units were found")
        hass.data[DOMAIN][entry.entry_id] = client
        await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
        # Zones now sit on the aircon device: keep their rooms, drop the old
        # per-zone devices (#11). Runs after the platforms have registered them.
        # Housekeeping only, so a failure is logged, not fatal.
        try:
            migrate_zone_devices(
                dr.async_get(hass), er.async_get(hass), er.async_entries_for_device,
                client.groups_by_id,
            )
        except Exception:
            _LOGGER.exception("Could not move AirTouch zones onto the aircon device")
    except BaseException:
        # Incomplete setup (including a timeout) must not leave TCP tasks or
        # sockets behind when Home Assistant retries the config entry.
        # (From slippery-carrot's AirTouch 2+ Enhanced v0.5.2.)
        hass.data[DOMAIN].pop(entry.entry_id, None)
        await client.stop()
        raise

    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    if unload_ok := await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        client: At2PlusClient = hass.data[DOMAIN].pop(entry.entry_id)
        await client.stop()

    return unload_ok
