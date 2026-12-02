"""Issue #11: moving zones onto the aircon device keeps their rooms (areas)."""
from types import SimpleNamespace

from custom_components.airtouch2plus.zone_migration import migrate_zone_devices


class FakeDeviceRegistry:
    def __init__(self, devices):
        self.devices = {d.id: d for d in devices}
        self.removed = []

    def async_get_device(self, identifiers):
        return next((d for d in self.devices.values() if d.identifiers & identifiers), None)

    def async_remove_device(self, device_id):
        self.removed.append(device_id)
        del self.devices[device_id]


class FakeEntityRegistry:
    def __init__(self, entries):
        self.entries = {e.entity_id: e for e in entries}

    def async_get_entity_id(self, domain, platform, unique_id):
        return next((e.entity_id for e in self.entries.values()
                     if e.domain == domain and e.unique_id == unique_id), None)

    def async_get(self, entity_id):
        return self.entries.get(entity_id)

    def async_update_entity(self, entity_id, **changes):
        for key, value in changes.items():
            setattr(self.entries[entity_id], key, value)

    def async_remove(self, entity_id):
        del self.entries[entity_id]


def entries_for_device(registry, device_id, include_disabled_entities=False):
    return [e for e in registry.entries.values() if e.device_id == device_id]


def device(device_id, group_id, area_id):
    return SimpleNamespace(id=device_id, area_id=area_id,
                           identifiers={("airtouch2plus", f"at2plus_group_{group_id}")})


def entry(entity_id, unique_id, device_id="aircon", area_id=None):
    return SimpleNamespace(entity_id=entity_id, unique_id=unique_id, device_id=device_id,
                           area_id=area_id, domain=entity_id.split(".")[0])


def run(devices, entries, group_ids):
    dev_reg, ent_reg = FakeDeviceRegistry(devices), FakeEntityRegistry(entries)
    migrate_zone_devices(dev_reg, ent_reg, entries_for_device, group_ids)
    return dev_reg, ent_reg


def test_zone_entities_take_the_old_zone_device_area():
    _, ent_reg = run(
        [device("old0", 0, "living_room")],
        [entry("fan.living", "at2plus_group_0"), entry("number.living_damper", "at2plus_group_0_damper")],
        [0],
    )
    assert ent_reg.async_get("fan.living").area_id == "living_room"
    assert ent_reg.async_get("number.living_damper").area_id == "living_room"


def test_damper_slider_takes_its_zone_area():
    _, ent_reg = run(
        [],
        [entry("fan.living", "at2plus_group_0", area_id="living_room"),
         entry("number.living_damper", "at2plus_group_0_damper")],
        [0],
    )
    assert ent_reg.async_get("number.living_damper").area_id == "living_room"


def test_damper_slider_keeps_an_area_set_on_it():
    _, ent_reg = run(
        [],
        [entry("fan.living", "at2plus_group_0", area_id="living_room"),
         entry("number.living_damper", "at2plus_group_0_damper", area_id="lounge")],
        [0],
    )
    assert ent_reg.async_get("number.living_damper").area_id == "lounge"


def test_old_damper_sensor_is_removed():
    _, ent_reg = run(
        [],
        [entry("fan.living", "at2plus_group_0"),
         entry("sensor.living_damper", "at2plus_group_0_damper"),
         entry("number.living_damper", "at2plus_group_0_damper")],
        [0],
    )
    assert ent_reg.async_get("sensor.living_damper") is None
    assert ent_reg.async_get("number.living_damper") is not None


def test_an_area_already_set_on_the_entity_is_kept():
    _, ent_reg = run(
        [device("old0", 0, "living_room")],
        [entry("fan.living", "at2plus_group_0", area_id="lounge")],
        [0],
    )
    assert ent_reg.async_get("fan.living").area_id == "lounge"


def test_the_empty_old_zone_device_is_removed():
    dev_reg, _ = run(
        [device("old0", 0, "living_room"), device("old1", 1, "kitchen")],
        [entry("fan.living", "at2plus_group_0"), entry("fan.kitchen", "at2plus_group_1")],
        [0, 1],
    )
    assert dev_reg.removed == ["old0", "old1"]


def test_an_old_zone_device_still_holding_entities_is_kept():
    dev_reg, _ = run(
        [device("old0", 0, "living_room")],
        [entry("fan.living", "at2plus_group_0", device_id="old0")],
        [0],
    )
    assert dev_reg.removed == []


def test_nothing_happens_once_migrated():
    dev_reg, ent_reg = run([], [entry("fan.living", "at2plus_group_0", area_id="living_room")], [0])
    assert dev_reg.removed == []
    assert ent_reg.async_get("fan.living").area_id == "living_room"
