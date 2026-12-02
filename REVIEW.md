# Review guide

## What failure looks like here
- An entity's unique ID changes: HA creates a new entity, and Adam's automations, helpers and dashboard point at a dead one.
- The aircon or a zone does something nobody asked for: a command sent on start-up, reload or reconnect, or a different command than the one requested.
- The connection dies and doesn't come back, or entities show stale values instead of going unavailable.
- Blocking I/O in the event loop, or an unhandled exception in the read loop, which takes HA's startup or the integration down.
- A migration (registry or device clean-up) that isn't idempotent or removes something the user set (area, name).
- Private details in a public file, test, commit or PR body (see "Public repo" in CLAUDE.md). Any such finding fails the PR.

## Always check
- Unique ID formats are unchanged (list in CLAUDE.md); any new one has a migration and a test.
- A new platform is in `PLATFORMS` in `__init__.py` and has its stub in `tests/ha_stubs.py`.
- Protocol encode and decode changes have a byte-level test against a captured frame, including the CRC.
- Commands to the controller only happen in response to a user or service call; set-up and reconnect only read.
- Migration code runs safely twice and only fills an area or name when the user hasn't set one.

## Skip
- `custom_components/airtouch2plus/airtouch2/at2/` and `protocol/at2/` (original AirTouch 2, not 2+; not used by this fork's maintainer).

## Nit cap
5

## Evidence
Every finding names a file and line. A guess from a filename is not a finding.
