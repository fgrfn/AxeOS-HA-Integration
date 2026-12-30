# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

- Support documented firmware setting endpoints and device-specific ASIC options with guarded legacy fallback.
- Add optional miner password, reauthentication and reconfiguration.

### Fixed
- Accept every successful HTTP 2xx response for miner commands, including
  firmware variants that acknowledge commands with 202 or 204.
- Normalize pasted HTTP miner URLs before storing config entries and reject
  unsupported schemes, credentials, paths, queries, and invalid ports.

### Added
- Mining switch to pause and resume mining (AxeOS v2.14.0+, where the firmware
  exposes pause/resume APIs)
- Pool Dashboard sensor now also links to the per-address dashboards of
  Public Pool (`public-pool.io`), CKPool Solo (`solo`/`eusolo`/`ausolo.ckpool.org`)
  OCEAN (`mine.ocean.xyz`) and
  HashedMax (`btc`/`eu.btc.hmpool.io`), in addition to BTC PoW Lab
- English and German translations for every sensor, binary sensor, number, switch,
  and button entity

### Changed
- Entity metadata is defined with Home Assistant `EntityDescription` classes
  instead of positional tuples and hard-coded entity names

## [1.11.0] - 2026-07-13

### Fixed
- Options flow crashed on Home Assistant 2025.12+: removed the deprecated explicit
  `self.config_entry` assignment in `AxeOSOptionsFlowHandler` (support removed by HA core in 2025.12)
- `DataUpdateCoordinator` is now created with an explicit `config_entry` (implicit
  access was deprecated and stopped working in HA 2025.11)
- Hashrate history no longer loses the first sample during setup and no longer risks
  a `KeyError` when an update runs while the entry is being unloaded
- Service definitions no longer offer a `target:` selector; the services expect a
  single `entity_id` field, and target selection passed an incompatible list
- Test suite updated to match the actual sensor/binary sensor implementations
  (previously referenced a non-existent `AxeOSSensor` class)

### Changed
- Minimum supported Home Assistant version is now 2024.11
- Initial refresh uses `async_config_entry_first_refresh()`
- `FlowResult` replaced with `ConfigFlowResult`, `EntityCategory` imported from
  `homeassistant.const`, platform list uses the `Platform` enum
- Added GitHub Actions workflow that runs the pytest suite on pushes and pull requests

## [1.0.9] - 2025-02-03

### Fixed
- Changed unit of measurement from 'bytes' to 'B' for data_size sensors (freeHeap, freeHeapInt)
- Removed invalid CONFIG entity category from 27 sensor entities (changed to DIAGNOSTIC)
- Removed invalid CONFIG entity category from 5 binary sensor entities (screen/fan settings)
- Fixed Home Assistant validation errors preventing entities from being added
- All entities now comply with Home Assistant entity category requirements

## [1.0.8] - 2025-02-03

### Added
- Full NerdAxe device support with 25+ additional sensors
- Extended hashrate metrics (1 minute, 10 minutes, 1 hour, 1 day averages)
- Min/Max power and voltage sensors for NerdAxe
- PID controller value sensors (P, I, D values and target temperature)
- Stratum pool details (pool mode, balance, total best difficulty)
- Additional fan control (manual fan speed, fan RPM)
- Hardware diagnostics (duplicate nonces, found blocks, reset reason)
- VR frequency monitoring and configuration
- Nested data path support for complex API structures

### Improved
- IP address sensor now supports both "ip" and "hostip" fields
- Binary sensors support nested paths (e.g., stratum.usingFallback)
- Better compatibility with both BitAxe and NerdAxe devices
- Enhanced get_value() functions for nested data extraction

## [1.0.7] - 2025-02-03

### Added
- Number entities for editable values (fan speed, frequency, core voltage)
- Custom services (restart_miner, set_frequency, set_voltage)
- Unit tests for API, sensors, and binary sensors
- Service definitions with proper UI selectors in services.yaml
- Test documentation in tests/README.md

### Improved
- Services are now properly registered and unloaded with the integration
- API methods for setting frequency, voltage, and fan speed
- Better code coverage with pytest test suite

## [1.0.1] - 2026-02-02

## [1.0.0] - 2026-02-02

### Added
- Hide temperature sensors option in configuration
- Update listener for options changes (scan interval, logging level, hide sensors)
- info.md for HACS integration sidebar
- LICENSE file (MIT)
- Proper .gitignore file
- This CHANGELOG.md

### Fixed
- Missing `sensor_key` property in sensor entity causing AttributeError
- Missing `restart_system()` method in AxeOSAPI class
- Duplicate AxeOSAPI class definition in button.py
- Scan interval now properly uses options instead of config data
- Options flow now triggers integration reload on change

### Changed
- Moved duplicate files from root to proper location in custom_components
- Repository structure now fully HACS-compatible
- Improved error handling in API restart method

## [1.0.4] - 2025-07-16

### Added
- Connection Status Sensor showing online/offline state
- Historical Statistics with min/max/average hashrate as attributes
- Advanced UI Options for scan interval and logging level
- Diagnostic Attributes showing last error and rejected share reasons
- Multi-Miner Support for managing multiple miners independently
- Internationalization support via translation files
- Custom icon for integration and HACS

### Improved
- Device registration for better entity grouping
- Error handling and UI feedback
- Storage and display of historical sensor data
- Documentation in README

### Fixed
- Entity-to-device assignment issues
- Stability when miners are temporarily unreachable
- URL construction for API access

## [1.0.0] - Initial Release

### Added
- Initial release of AxeOS-HA-Integration
- Basic sensor support for BitAxe miners
- Restart button entity
- Configuration flow
- HACS support
