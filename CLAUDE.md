# AirTouch 2+ integration (aramshaw fork)

Home Assistant custom integration for the Polyaire AirTouch 2+ ducted aircon controller. Domain `airtouch2plus`. Installed through HA's Marketplace from this repo's GitHub releases.

## Public repo

Everything written here is public: code, tests, commits, issues, PR bodies, review reports and comments. Never include:
- IP addresses, hostnames, MAC addresses, serial numbers, tokens or keys
- local file paths, or links to private notes or private repos
- occupancy, presence, schedules, "house is empty" times, or history exports from anyone's home
- personal names or email addresses beyond GitHub handles

Tests and examples use made-up zones, temperatures and addresses. Analysis of real household data stays outside the repo; an issue states only the conclusion it needs.

## How the maintainer's agent sessions work

This applies to the maintainer's Claude Code agent fleet, not to outside contributors (who are welcome to open issues and PRs the usual way). Changes go through an issue and `/issue-coordinator`. A maintainer session that isn't the coordinator or one of its agents files an issue for a code change; it doesn't edit application code. Planning and triage: `/pm-coordinator`. The config sets `audience: public`: the fleet's public-repo rules add commit-identity and outside-PR checks on top of the list above.

## Conventions

- **Trunk is `master`.** Short-lived branches off it, merged by PR, then deleted. Releases are cut from `master`.
- **The bundled library is the master copy.** `custom_components/airtouch2plus/airtouch2` is the library (forked from `nathanvdh/airtouch2-python`); its tests live in `tests/library`. The library fork on GitHub is only for PRs to Nathan.
- **Tests run without Home Assistant.** HA isn't installed locally or in CI. Entity tests import HA through the stand-ins in `tests/ha_stubs.py`; a new HA import (platform, enum, helper) needs a stub there first.
- **Entity unique IDs never change.** Users' automations, helpers and dashboards use the entity IDs HA derives from them (`at2plus_ac_<n>`, `at2plus_group_<n>`, `at2plus_group_<n>_damper`, `at2plus_ac_<n>_favourite`, `at2plus_console_<n>_temperature`, `at2plus_ac_<n>_tcp_connection[_uptime]`). A change that needs a new one also migrates the registry entry.
- **No blocking I/O in the event loop.** All controller traffic goes through the library's asyncio client.
- **Protocol changes** are tested at the byte level against captured frames; the decoded protocol notes are in the library fork's `docs/airtouch2plus-protocol.md`.
- Python 3.12 and 3.13 (CI matrix). Run the gate (ruff, then tests) with `python scripts/check.py`; tests alone with `python -m pytest tests`.
- Australian English in user-facing text and docs.

## Releasing (the maintainer, never an agent)

1. Bump `version` in `custom_components/airtouch2plus/manifest.json`.
2. Move the `## [Unreleased]` block of `CHANGELOG.md` under the new version.
3. GitHub release `vX.Y.Z` from `master`, notes cut from that block.
4. Install through HA's Marketplace, restart HA, check the log and the changed behaviour.

## Coordinator config

```coordinator
repo: aramshaw/homeassistant-airtouch2plus
trunk: master
stack: python
gate: python scripts/check.py
mergeMode: always
audience: public
testFile: python -m pytest {file} -v
revertPath: custom_components/airtouch2plus/
manual: After the maintainer releases, installs through the Marketplace and restarts HA, the changed behaviour works on the real controller, all AirTouch entities are available and the HA log has no airtouch2plus errors
humanGatePaths: custom_components/airtouch2plus/zone_migration.py, custom_components/airtouch2plus/config_flow.py, custom_components/airtouch2plus/manifest.json, .github/**
changelog: CHANGELOG.md
artefactPaths: tmp/
deploy: the maintainer releases from master and installs through HA's Marketplace (see Releasing above); agents never release, never touch Home Assistant
```
