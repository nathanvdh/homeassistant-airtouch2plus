"""Issue #11: zones sit on the aircon device, each with a damper % slider."""
import asyncio
from types import SimpleNamespace

from airtouch2.at2plus.At2PlusGroup import At2PlusGroup
from airtouch2.protocol.at2plus.enums import GroupPower, GroupSetDamper, GroupSetPower
from airtouch2.protocol.at2plus.messages.GroupStatus import GroupStatus

from custom_components.airtouch2plus import number as number_platform
from custom_components.airtouch2plus import sensor as sensor_platform
from custom_components.airtouch2plus.Airtouch2PlusGroupEntity import (
    AirTouch2PlusGroupEntity,
)

AIRCON_DEVICE = {"identifiers": {("airtouch2plus", "at2plus_ac_0")}}


def make_client(connected=True):
    sent = []

    async def send(message):
        sent.append(message)

    return SimpleNamespace(
        aircons_by_id={0: object()},
        groups_by_id={},
        console_temperatures={},
        connected=connected,
        sent=sent,
        send=send,
        add_connection_callback=lambda cb: (lambda: None),
        add_console_temperature_callback=lambda cb: (lambda: None),
    )


def make_group(client, group_id=3, power=GroupPower.ON, damp=80, name="Living"):
    group = At2PlusGroup(GroupStatus(group_id, power, damp, False, False), client)
    group.name = name
    client.groups_by_id[group_id] = group
    return group


def make_zones(client, names=("Living", "Kitchen", "Sitting")):
    for group_id, name in enumerate(names):
        make_group(client, group_id=group_id, name=name)
    hass = SimpleNamespace(data={"airtouch2plus": {"entry": client}})
    entry = SimpleNamespace(entry_id="entry", async_on_unload=lambda func: None)
    return hass, entry


# Zone control (fan) entity


def test_zone_control_is_on_the_aircon_device():
    entity = AirTouch2PlusGroupEntity(make_group(make_client()))
    assert entity.device_info == AIRCON_DEVICE


def test_zone_control_unique_id_is_unchanged():
    entity = AirTouch2PlusGroupEntity(make_group(make_client()))
    assert entity.unique_id == "at2plus_group_3"


def test_zone_control_speed_moves_in_5_percent_steps_like_the_console():
    entity = AirTouch2PlusGroupEntity(make_group(make_client()))
    assert entity.speed_count == 20


# Damper % slider


def test_damper_slider_shows_the_damper_setting():
    damper = number_platform.AirTouch2PlusZoneDamper(make_group(make_client(), damp=80))
    assert damper.native_value == 80


def test_damper_slider_keeps_the_setting_while_the_zone_is_off():
    group = make_group(make_client(), power=GroupPower.OFF, damp=50)
    assert number_platform.AirTouch2PlusZoneDamper(group).native_value == 50


def test_damper_slider_identity_and_range():
    damper = number_platform.AirTouch2PlusZoneDamper(make_group(make_client()))
    assert damper.unique_id == "at2plus_group_3_damper"
    assert damper.name == "Living Damper"
    assert damper.native_unit_of_measurement == "%"
    assert (damper.native_min_value, damper.native_max_value, damper.native_step) == (0, 100, 5)
    assert damper.mode == "slider"
    assert damper.device_info == AIRCON_DEVICE


def test_damper_slider_name_falls_back_before_zone_names_arrive():
    damper = number_platform.AirTouch2PlusZoneDamper(make_group(make_client(), name=None))
    assert damper.name == "Group 3 Damper"


def test_damper_slider_sets_the_damper():
    client = make_client()
    damper = number_platform.AirTouch2PlusZoneDamper(make_group(client))

    asyncio.run(damper.async_set_native_value(45.0))

    [message] = client.sent
    [settings] = message.settings
    assert (settings.id, settings.damp_mode, settings.power, settings.damp) == (
        3, GroupSetDamper.SET, GroupSetPower.UNCHANGED, 45)


def test_damper_slider_unavailable_while_disconnected():
    damper = number_platform.AirTouch2PlusZoneDamper(make_group(make_client(connected=False)))
    assert damper.available is False


def test_number_setup_adds_a_damper_slider_for_every_zone():
    hass, entry = make_zones(make_client())
    added = []

    asyncio.run(number_platform.async_setup_entry(hass, entry, lambda ents: added.extend(ents)))

    assert sorted(d.unique_id for d in added) == [
        "at2plus_group_0_damper", "at2plus_group_1_damper", "at2plus_group_2_damper"]


def test_sensor_setup_no_longer_adds_damper_sensors():
    hass, entry = make_zones(make_client())
    added = []

    asyncio.run(sensor_platform.async_setup_entry(hass, entry, lambda ents: added.extend(ents)))

    assert not [e for e in added if getattr(e, "unique_id", "").endswith("_damper")]
