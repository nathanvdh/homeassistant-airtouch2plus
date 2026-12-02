"""Issue #11: setup runs the zone-device migration after the platforms load."""
import asyncio
from types import SimpleNamespace

import custom_components.airtouch2plus as integration


class FakeClient:
    def __init__(self, host):
        self.aircons_by_id = {0: object()}
        self.groups_by_id = {0: object(), 1: object(), 2: object()}

    async def connect(self):
        return True

    def run(self):
        pass

    async def wait_for_ac(self):
        pass

    async def stop(self):
        pass


def test_setup_migrates_zone_devices_after_platforms_load(monkeypatch):
    calls = []

    async def forward(entry, platforms):
        calls.append("platforms")

    def migrate(dev_reg, ent_reg, entries_for_device, group_ids):
        calls.append(("migrate", sorted(group_ids)))

    monkeypatch.setattr(integration, "At2PlusClient", FakeClient)
    monkeypatch.setattr(integration, "migrate_zone_devices", migrate)
    hass = SimpleNamespace(data={}, config_entries=SimpleNamespace(async_forward_entry_setups=forward))
    entry = SimpleNamespace(entry_id="e1", data={"host": "192.0.2.1"})

    assert asyncio.run(integration.async_setup_entry(hass, entry)) is True
    assert calls == ["platforms", ("migrate", [0, 1, 2])]


def test_the_damper_slider_platform_is_loaded():
    assert "number" in integration.PLATFORMS


def test_a_failed_migration_does_not_stop_the_integration(monkeypatch):
    async def forward(entry, platforms):
        pass

    def migrate(*args):
        raise RuntimeError("registry trouble")

    monkeypatch.setattr(integration, "At2PlusClient", FakeClient)
    monkeypatch.setattr(integration, "migrate_zone_devices", migrate)
    hass = SimpleNamespace(data={}, config_entries=SimpleNamespace(async_forward_entry_setups=forward))
    entry = SimpleNamespace(entry_id="e1", data={"host": "192.0.2.1"})

    assert asyncio.run(integration.async_setup_entry(hass, entry)) is True
    assert "e1" in hass.data["airtouch2plus"]
