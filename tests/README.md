# Tests für AxeOS HA Integration

Diese Integration enthält Unit-Tests für API, Konfiguration, Entitäten und Dienste. GitHub Actions prüft Home Assistant 2024.11 (Python 3.12) und 2026.9 und 2026.12.4 (Python 3.14.2), mindestens 80 % Coverage, Ruff, Versionskonsistenz und Sicherheitsprüfungen.

## Installation der Test-Abhängigkeiten

```bash
pip install -r requirements-test.txt
ruff check .
```

## Tests ausführen

Alle Tests ausführen:
```bash
pytest tests/
```

Mit Coverage-Report:
```bash
pytest --cov=custom_components.axeos_ha_integration --cov-report=html tests/
```

Einzelne Test-Dateien ausführen:
```bash
pytest tests/test_api.py
pytest tests/test_sensor.py
pytest tests/test_binary_sensor.py
```

## Test-Struktur

- `test_api.py` - HTTP-API, modernes PATCH und Legacy-Fallback, Authentifizierung, keine Wiederholung bei Fehlern und ASIC-Optionen
- `test_config_flow.py` - Konfiguration, Passwort und Reauth
- `test_init.py`, `test_runtime_data.py` - Setup, Laufzeitdaten und Entladen
- `test_number.py`, `test_switch.py` - Gerätewerte, Verfügbarkeit, dynamische ASIC-Grenzen, Mining-Steuerung
- `test_button.py`, `test_services.py` - Aktionen, Dienste und Fehlerverhalten
- `test_sensor.py` - Tests für die Sensor-Entitäten
- `test_binary_sensor.py` - Tests für die Binary-Sensor-Entitäten
- `conftest.py` - Pytest-Konfiguration und gemeinsame Fixtures

## Hinweise

Die Tests verwenden Mocks für aiohttp und Home Assistant Komponenten, daher ist keine echte BitAxe-Hardware erforderlich.
