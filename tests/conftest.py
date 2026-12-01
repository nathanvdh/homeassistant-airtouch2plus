"""Make the bundled airtouch2 library importable as `airtouch2` in tests."""
import os
import sys

sys.path.insert(
    0,
    os.path.join(os.path.dirname(__file__), "..", "custom_components", "airtouch2plus"),
)
