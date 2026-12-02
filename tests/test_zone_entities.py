"""Issue #11: zones sit on the aircon device, each with a damper % sensor."""
import asyncio
from types import SimpleNamespace

from airtouch2.at2plus.At2PlusGroup import At2PlusGroup
from airtouch2.protocol.at2plus.enums import GroupPower
from airtouch2.protocol.at2plus.messages.GroupStatus import GroupStatus

from custom_components.airtouch2plus import sensor as sensor_platform
from custom_components.airtouch2plus.Airtouch2PlusGroupEntity import (
    AirTouch2PlusGroupEntity,
)

AIRCON_DEVICE = {"identifiers": {("airtouch2plus", "at2plus_ac_0")}}


def make_client(connected=True):
    return SimpleNamespace(
        aircons_by_id={0: object()},
        groups_by_id={},
        console_temperatures={},
        connected=connected,
        add_connection_callback=lambda cb: (lambda: None),
        add_console_temperature_callback=lambda cb: (lambda: None),
    )


def make_group(client, group_id=3, power=GroupPower.ON, damp=80, name="Living"):
    group = At2PlusGroup(GroupStatus(group_id, power, damp, False, False), client)
    group.name = name
    client.groups_by_id[group_id] = group
    return group


# Zone control (fan) entity


def test_zone_control_is_on_the_aircon_device():
    entity = AirTouch2PlusGroupEntity(make_group(make_client()))
    assert entity.device_info == AIRCON_DEVICE


def test_zone_control_unique_id_is_unchanged():
    entity = AirTouch2PlusGroupEntity(make_group(make_client()))
    assert entity.unique_id == "at2plus_group_3"


# Damper % sensor


def test_damper_sensor_reads_the_damper_percentage():
    damper = sensor_platform.AirTouch2PlusZoneDamper(make_group(make_client(), damp=80))
    assert damper.native_value == 80


def test_damper_sensor_reads_zero_when_the_zone_is_off():
    group = make_group(make_client(), power=GroupPower.OFF, damp=50)
    assert sensor_platform.AirTouch2PlusZoneDamper(group).native_value == 0


def test_damper_sensor_reads_the_damper_in_turbo():
    group = make_group(make_client(), power=GroupPower.TURBO, damp=100)
    assert sensor_platform.AirTouch2PlusZoneDamper(group).native_value == 100


def test_damper_sensor_identity_and_units():
    damper = sensor_platform.AirTouch2PlusZoneDamper(make_group(make_client()))
    assert damper.unique_id == "at2plus_group_3_damper"
    assert damper.name == "Living Damper"
    assert damper.native_unit_of_measurement == "%"
    assert damper.state_class == "measurement"
    assert damper.device_info == AIRCON_DEVICE


def test_damper_sensor_name_falls_back_before_zone_names_arrive():
    damper = sensor_platform.AirTouch2PlusZoneDamper(make_group(make_client(), name=None))
    assert damper.name == "Group 3 Damper"


def test_damper_sensor_unavailable_while_disconnected():
    damper = sensor_platform.AirTouch2PlusZoneDamper(make_group(make_client(connected=False)))
    assert damper.available is False


def test_sensor_setup_adds_a_damper_sensor_for_every_zone():
    client = make_client()
    for group_id, name in enumerate(["Living", "Kitchen", "Sitting"]):
        make_group(client, group_id=group_id, name=name)
    hass = SimpleNamespace(data={"airtouch2plus": {"entry": client}})
    entry = SimpleNamespace(entry_id="entry", async_on_unload=lambda func: None)
    added = []

    asyncio.run(sensor_platform.async_setup_entry(hass, entry, lambda ents: added.extend(ents)))

    dampers = [e for e in added if isinstance(e, sensor_platform.AirTouch2PlusZoneDamper)]
    assert sorted(d.unique_id for d in dampers) == [
        "at2plus_group_0_damper", "at2plus_group_1_damper", "at2plus_group_2_damper"]
