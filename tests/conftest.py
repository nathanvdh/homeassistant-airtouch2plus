"""Make the bundled airtouch2 library importable as `airtouch2` in tests.

The bundled copy is the master copy of the library since v0.5.0. Its tests
are in tests/library (moved from aramshaw/airtouch2-python).

Note: the component folder also holds select.py, sensor.py etc. They would
shadow stdlib modules of the same name if imported after this point; pytest
and pytest-asyncio load asyncio (and so select) before conftest, so it is safe.
"""
import os
import sys

import ha_stubs

sys.path.insert(
    0,
    os.path.join(os.path.dirname(__file__), "..", "custom_components", "airtouch2plus"),
)
# The repo root, so entity tests can import custom_components.airtouch2plus.
sys.path.insert(1, os.path.join(os.path.dirname(__file__), ".."))
# Home Assistant is not installed here; entity tests use stand-ins (ha_stubs.py).
ha_stubs.install()
