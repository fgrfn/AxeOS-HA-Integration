<div align="center">

<img src="https://raw.githubusercontent.com/fgrfn/AxeOS-HA-Integration/main/brand/logo.png" alt="AxeOS HA Integration logo" width="200">

# AxeOS Home Assistant Integration

**Monitor and control your BitAxe & NerdAxe Bitcoin miners — right from Home Assistant.**

[![GitHub Release](https://img.shields.io/github/v/release/fgrfn/AxeOS-HA-Integration?style=for-the-badge)](https://github.com/fgrfn/AxeOS-HA-Integration/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=for-the-badge)](LICENSE)
[![Marketplace / HACS](https://img.shields.io/badge/Marketplace%20%2F%20HACS-Custom-41BDF5.svg?style=for-the-badge)](https://www.home-assistant.io/integrations/marketplace/#custom-repositories)

</div>

---

> **Personal learning project:** Built with the help of OpenAI Codex and Claude Code as a way to experiment, learn and create something useful.

## Features

| | |
|---|---|
| 📊 **Telemetry** | Power, hashrate (instant / 1m / 10m / 1h / 1d), temperatures, shares, difficulty, network, hardware diagnostics |
| 🎛️ **Full control** | Fan speed, frequency and core voltage as number entities, restart button, custom services for automations, plus pause/resume on supported firmware |
| 🔌 **Device support** | BitAxe (standard AxeOS firmware) and NerdAxe (extended API) with firmware-specific ASIC options and guarded legacy fallback |
| 🔒 **Optional API password** | HTTP Basic authentication, reauthentication and reconfiguration where supported |
| 🧩 **HA native** | Device classes, state classes, entity categories, long-term statistics, availability tracking |
| 🌍 **Multi-miner** | Unlimited miners as separate devices; English and German translations |

---

### Firmware compatibility and authentication

AxeOS settings use the documented `PATCH /api/system` endpoint. Legacy fork-specific controls are tried only if the endpoint explicitly returns HTTP 404 or 405. Clock and voltage writes use the firmware's advertised ASIC options when available; older firmware without these options retains the previous conservative limits. Manual fan speed updates the manual target without overriding automatic fan control, using the firmware's advertised `manualFanSpeed` field when present and the older stock `fanspeed` setting otherwise.

If your miner requires an API password, enter it when adding the integration or choose **Reconfigure** on an existing entry. A rejected request opens a reauthentication flow. A miner with public telemetry and protected commands can only validate a password when you retry a command; no test command is sent automatically. HTTP Basic authentication is not encrypted. Use a trusted, isolated LAN and do not expose the miner to the public internet.

## Installation

> **Requirement:** Home Assistant 2024.11 or newer.

### Home Assistant Marketplace (2026.11 and newer, recommended)

This integration is distributed as a custom repository, not a default Marketplace catalog entry.

1. Open **Settings** → **Marketplace**.
2. Select **Add from link** and enter `https://github.com/fgrfn/AxeOS-HA-Integration`.
3. Choose **Add**; connect your GitHub account if Home Assistant requests it.
4. Install **AxeOS HA Integration** and restart Home Assistant as prompted.

Existing installations migrated from HACS continue to use the same integration and folder. See the [Marketplace custom-repository instructions](https://www.home-assistant.io/integrations/marketplace/#custom-repositories).

### HACS (Home Assistant 2024.11–2026.10)

[![Open your Home Assistant instance and add this repository to HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=fgrfn&repository=AxeOS-HA-Integration&category=integration)

1. Open **HACS** in your Home Assistant instance
2. Click the **3-dot menu** (top right) → **Custom repositories**
3. Add repository:
   - **URL:** `https://github.com/fgrfn/AxeOS-HA-Integration`
   - **Category:** Integration
4. Search for **"AxeOS HA Integration"**, click **Download**, and restart Home Assistant

### Manual Installation

1. Download the [latest release](https://github.com/fgrfn/AxeOS-HA-Integration/releases)
2. Extract and copy the `axeos_ha_integration` folder to:
   ```
   /config/custom_components/axeos_ha_integration/
   ```
3. Restart Home Assistant

---

## Configuration

### Adding a Miner

[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=axeos_ha_integration)

1. Go to **Settings** → **Devices & Services** → **+ Add Integration**
2. Search for **"AxeOS HA Integration"**
3. Enter:
   - **Host:** IP address or hostname of your miner (e.g. `192.168.1.100`)
   - **Name:** Optional friendly name (e.g. "BitAxe Gamma")
   - **Miner password:** Optional; only needed if your firmware requires authentication.
   - **Scan Interval:** How often to poll data (default: 30 seconds)

### Options

After setup, click **Configure** on the integration to adjust:

| Option | Description | Default |
|--------|-------------|---------|
| **Scan Interval** | Update frequency in seconds | 30 |
| **Logging Level** | Debug, Info, Warning, Error | Info |
| **Hide Temperature Sensors** | Hide temp/vrTemp/temptarget | Disabled |

---

## Entities

<details>
<summary><b>Sensors</b> — click to expand</summary>

#### Power & Performance
- Power Consumption (W), Voltage (mV), Current (mA)
- Core Voltage Target & Actual (mV)
- Min/Max Power & Voltage limits
- Frequency (MHz)

#### Hashrate
- Current Hashrate (GH/s) with min/max/avg history attributes
- 1 minute / 10 minutes / 1 hour / 1 day averages
- Expected Hashrate

#### Temperature
- Chip Temperature (°C), VR Temperature (°C)
- Temperature Target & Overheat Temperature (°C)
- PID Controller values (P, I, D)

#### Mining Statistics
- Shares Accepted / Rejected (incl. rejection reasons)
- Best Difficulty (session & total), Pool Difficulty
- Found Blocks (session & total), Duplicate HW Nonces

#### Network
- IP Address, Hostname, MAC Address
- WiFi SSID, Status & Signal Strength (dBm)

#### Hardware
- ASIC Count & Model, Core Count
- Fan Speed (%) & RPM, Manual Fan Speed
- Free Heap Memory, Uptime

#### Configuration & Firmware
- Stratum URL / Port / User (incl. fallback)
- Firmware Version, Board/Device Model
- Running Partition, Last Reset Reason

#### NerdAxe Specific
- VR Frequency, Job Interval
- Pool Mode & Balance, Stratum pool details
- Pool Dashboard link for BTC PoW Lab, Public Pool, CKPool Solo, OCEAN and HashedMax
- Default Theme

</details>

<details>
<summary><b>Binary Sensors</b> — click to expand</summary>

- Overheat Mode
- Using Fallback Stratum
- Shutdown Status
- Keep Stratum Connection
- OTP Status
- Enonce Subscribe settings

</details>

<details>
<summary><b>Controls</b> — click to expand</summary>

#### Number Entities
- **Fan Speed** — manual target slider (0–100%; automatic fan control is not disabled)
- **Frequency** — box (firmware-supported values; legacy 200–600 MHz)
- **Core Voltage** — box (firmware-supported values; legacy 1000–1400 mV)

#### Switches
- Auto Fan Speed, Invert Fan Polarity
- Flip Screen, Invert Screen, Auto Screen Off
- **Mining** — pause/resume mining (available when the firmware reports a supported `miningPaused` state, including AxeOS v2.14.0+)

#### Button
- **Restart** — reboot the miner

#### Services
- `axeos_ha_integration.restart_miner`
- `axeos_ha_integration.set_frequency`
- `axeos_ha_integration.set_voltage`
- `axeos_ha_integration.set_fanspeed`

</details>

---

## Automation Examples

### Notify on High Temperature

Leave native thermal protections enabled. Do not automatically restart an overheating miner; investigate cooling first. Choose a temperature threshold appropriate for your specific miner.

```yaml
automation:
  - alias: "Notify on High Miner Temperature"
    trigger:
      - platform: numeric_state
        entity_id: sensor.bitaxe_gamma_chip_temperature
        above: 75
    action:
      - action: notify.mobile_app
        data:
          title: "Miner temperature warning"
          message: "Check miner cooling before continuing operation."
```

### Notify on Low Hashrate

```yaml
automation:
  - alias: "Alert on Low Hashrate"
    trigger:
      - platform: numeric_state
        entity_id: sensor.bitaxe_gamma_current_hashrate
        below: 400
        for:
          minutes: 5
    action:
      - action: notify.mobile_app
        data:
          title: "⚠️ Miner Alert"
          message: "BitAxe Gamma hashrate dropped to {{ states('sensor.bitaxe_gamma_current_hashrate') }} GH/s"
```

### Adjust Manual Fan Target Based on Temperature

Use this only when deliberately operating with manual fan mode. The automation does not turn off automatic fan control or native thermal protection; replace entity IDs with those from your installation.

```yaml
automation:
  - alias: "Dynamic Fan Control"
    trigger:
      - platform: numeric_state
        entity_id: sensor.bitaxe_gamma_chip_temperature
        above: 60
    condition:
      - condition: state
        entity_id: switch.bitaxe_gamma_automatic_fan_speed
        state: "off"
    action:
      - action: number.set_value
        target:
          entity_id: number.bitaxe_gamma_fan_speed
        data:
          value: 100
```

### Service Calls

The services take the miner entity as a data field. Frequency and core voltage examples are illustrative only; use values offered by your particular device, not arbitrary overclocking values.

```yaml
# Restart miner
action: axeos_ha_integration.restart_miner
data:
  entity_id: sensor.bitaxe_gamma_power_consumption

# Set frequency
action: axeos_ha_integration.set_frequency
data:
  entity_id: sensor.bitaxe_gamma_power_consumption
  frequency: 525

# Set voltage
action: axeos_ha_integration.set_voltage
data:
  entity_id: sensor.bitaxe_gamma_power_consumption
  voltage: 1250
```

---

## Dashboard Examples

<details>
<summary><b>Entities Card</b></summary>

```yaml
type: entities
title: BitAxe Gamma
entities:
  - entity: sensor.bitaxe_gamma_power_consumption
    name: Power
  - entity: sensor.bitaxe_gamma_current_hashrate
    name: Hashrate
  - entity: sensor.bitaxe_gamma_chip_temperature
    name: Temperature
  - entity: sensor.bitaxe_gamma_accepted_shares
    name: Shares
  - entity: number.bitaxe_gamma_fan_speed
    name: Fan Speed
  - entity: button.bitaxe_gamma_restart
    name: Restart
```

</details>

<details>
<summary><b>Gauge Card</b></summary>

```yaml
type: gauge
entity: sensor.bitaxe_gamma_chip_temperature
name: Temperature
min: 0
max: 100
severity:
  green: 0
  yellow: 65
  red: 75
```

</details>

<details>
<summary><b>History Graph Card</b></summary>

```yaml
type: history-graph
entities:
  - entity: sensor.bitaxe_gamma_current_hashrate
  - entity: sensor.bitaxe_gamma_power_consumption
  - entity: sensor.bitaxe_gamma_chip_temperature
hours_to_show: 24
refresh_interval: 0
```

</details>

---

## Changelog

See [CHANGELOG.md](CHANGELOG.md) for version history and changes.

**Latest release:** See the live [release listing](https://github.com/fgrfn/AxeOS-HA-Integration/releases). The development branch can contain unreleased changes.

## Automated checks

CI runs Ruff, pytest with coverage on Home Assistant 2024.11, 2026.9 and 2026.12.4, version consistency checks and security/secret scans. The regression tests use mocked API responses; device-specific compatibility and actual hardware controls still require testing with the relevant firmware.

---

## License

This project is licensed under the [MIT License](LICENSE).

---

## Links

- **GitHub Repository:** [fgrfn/AxeOS-HA-Integration](https://github.com/fgrfn/AxeOS-HA-Integration)
- **Issue Tracker:** [Report Issues](https://github.com/fgrfn/AxeOS-HA-Integration/issues)
- **BitAxe Project:** [BitMaker-hub/ESP-Miner](https://github.com/BitMaker-hub/ESP-Miner)
- **NerdAxe Firmware:** [BitMaker-hub/ESP-Miner-NerdAxe](https://github.com/BitMaker-hub/ESP-Miner-NerdAxe)
- **Home Assistant:** [home-assistant.io](https://www.home-assistant.io/)
- **Marketplace:** [Home Assistant Marketplace](https://www.home-assistant.io/integrations/marketplace/)
- **Legacy HACS:** [hacs.xyz](https://hacs.xyz/)

---

<p align="center">
  <b>Made with ❤️ for the Bitcoin mining community</b>
</p>
