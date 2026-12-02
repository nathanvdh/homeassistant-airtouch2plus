# Changelog

What changed for someone running this integration. Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Versions before 0.5.0: see the [GitHub releases](https://github.com/aramshaw/homeassistant-airtouch2plus/releases).

## [Unreleased]

## [0.5.2] - 2026-12-02

### Added
- A `<zone> Damper` slider per zone (0-100%, 5% steps) on the aircon device. It shows the damper setting even while the zone is off, and moving it sets the damper without turning the zone on (#11).

### Changed
- The zone control's + / - moves 5%, matching the console.

### Removed
- The read-only `<zone> Damper` sensor from 0.5.1, removed on the first start. Each slider takes its zone's area.

## [0.5.1] - 2026-12-02

### Changed
- Every zone control now sits on the aircon device, like the app's Zones screen. Entity IDs are unchanged. On the first start each zone's area is copied onto its entities and the empty per-zone devices are removed (#11).

### Added
- A read-only `<zone> Damper` % sensor per zone.

## [0.5.0] - 2026-12-01

### Changed
- Connection handling rewrite (from slippery-carrot's AirTouch 2+ Enhanced): one supervisor owns reconnects with bounded backoff, a garbled message resets the session, a failed command raises an error instead of being lost, and sockets close on reload and failed setup.
- TCP keepalive: a dead connection is noticed in about 10 seconds instead of about 16 minutes.

### Added
- TCP connection and TCP connection uptime diagnostic entities.

### Fixed
- `ImportError` for `UnitOfTemperature` on Home Assistant 2026.11 (#4).
- Console temperature read 1.2 °C low.
