"""Constants for AxeOS-HA-Integration."""

DOMAIN = "axeos_ha_integration"
DEFAULT_SCAN_INTERVAL = 30  # in seconds
MIN_SCAN_INTERVAL = 1  # prevent zero/negative coordinator update loops

CONF_HOST = "host"
CONF_NAME = "name"
CONF_PASSWORD = "password"

API_SYSTEM = "/api/system"
API_SYSTEM_INFO = "/api/system/info"
API_SYSTEM_ASIC = "/api/system/asic"
API_SYSTEM_RESTART = "/api/system/restart"
API_SYSTEM_FREQUENCY = "/api/system/frequency"
API_SYSTEM_VOLTAGE = "/api/system/voltage"
API_SYSTEM_FANSPEED = "/api/system/fanspeed"
API_SYSTEM_PAUSE = "/api/system/pause"
API_SYSTEM_RESUME = "/api/system/resume"
