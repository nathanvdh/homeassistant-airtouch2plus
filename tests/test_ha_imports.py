"""HA 2026.11 removed constants from homeassistant.components.climate (fork issue #4)."""
import ast
import os

COMPONENT = os.path.join(
    os.path.dirname(__file__), "..", "custom_components", "airtouch2plus"
)
MOVED_TO_CONST = {"UnitOfTemperature", "ATTR_TEMPERATURE", "PRECISION_WHOLE"}


def test_climate_constants_come_from_homeassistant_const():
    for name in os.listdir(COMPONENT):
        if not name.endswith(".py"):
            continue
        with open(os.path.join(COMPONENT, name), encoding="utf-8") as f:
            tree = ast.parse(f.read())
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module == "homeassistant.components.climate":
                bad = MOVED_TO_CONST & {alias.name for alias in node.names}
                assert not bad, f"{name} imports {sorted(bad)} from homeassistant.components.climate"
