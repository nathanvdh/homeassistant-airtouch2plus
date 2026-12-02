"""Minimal stand-ins for the Home Assistant modules the integration imports.

Home Assistant is not installed in CI or locally, so entity tests load these
instead. They cover only what the integration uses: enough to construct
entities and read their properties. Real behaviour (state writing, the
registries) is not simulated here; tests pass fakes where they need them.
"""
from __future__ import annotations

import enum
import sys
import types


def _module(name: str, **attrs) -> types.ModuleType:
    mod = types.ModuleType(name)
    mod.__dict__.update(attrs)
    sys.modules[name] = mod
    return mod


class _Entity:
    """Reads the `_attr_*` class attributes the way Home Assistant does."""

    hass = None

    def __getattr__(self, name: str):
        if name.startswith("_"):
            raise AttributeError(name)
        try:
            return object.__getattribute__(self, f"_attr_{name}")
        except AttributeError:
            raise AttributeError(name) from None

    def async_on_remove(self, func) -> None:
        pass

    def async_write_ha_state(self) -> None:
        pass


class FanEntityFeature(enum.IntFlag):
    SET_SPEED = 1
    TURN_OFF = 16
    TURN_ON = 32


class SensorDeviceClass(enum.StrEnum):
    DURATION = "duration"
    TEMPERATURE = "temperature"


class SensorStateClass(enum.StrEnum):
    MEASUREMENT = "measurement"


class UnitOfTemperature(enum.StrEnum):
    CELSIUS = "°C"


class UnitOfTime(enum.StrEnum):
    SECONDS = "s"


class NumberMode(enum.StrEnum):
    AUTO = "auto"
    BOX = "box"
    SLIDER = "slider"


class Platform(enum.StrEnum):
    BINARY_SENSOR = "binary_sensor"
    CLIMATE = "climate"
    FAN = "fan"
    NUMBER = "number"
    SELECT = "select"
    SENSOR = "sensor"


class ConfigEntryNotReady(Exception):
    pass


def install() -> None:
    """Register the stand-ins, unless the real Home Assistant is importable."""
    try:
        import homeassistant  # noqa: F401

        return
    except ImportError:
        pass

    _module("homeassistant")
    _module("homeassistant.components")
    _module("homeassistant.components.fan", FanEntity=type("FanEntity", (_Entity,), {}),
            FanEntityFeature=FanEntityFeature)
    _module("homeassistant.components.number", NumberEntity=type("NumberEntity", (_Entity,), {}),
            NumberMode=NumberMode)
    _module("homeassistant.components.sensor", SensorEntity=type("SensorEntity", (_Entity,), {}),
            SensorDeviceClass=SensorDeviceClass, SensorStateClass=SensorStateClass)
    _module("homeassistant.config_entries", ConfigEntry=object)
    _module("homeassistant.const", CONF_HOST="host", PERCENTAGE="%", Platform=Platform,
            UnitOfTemperature=UnitOfTemperature, UnitOfTime=UnitOfTime)
    _module("homeassistant.core", HomeAssistant=object, callback=lambda func: func)
    _module("homeassistant.exceptions", ConfigEntryNotReady=ConfigEntryNotReady)
    _module("homeassistant.helpers")
    _module("homeassistant.helpers.device_registry", async_get=lambda hass: None)
    _module("homeassistant.helpers.entity", DeviceInfo=dict)
    _module("homeassistant.helpers.entity_registry", async_get=lambda hass: None,
            async_entries_for_device=lambda *a, **k: [])
    _module("homeassistant.helpers.entity_platform", AddEntitiesCallback=object)
    _module("homeassistant.helpers.event", async_track_time_interval=lambda *a, **k: None)
