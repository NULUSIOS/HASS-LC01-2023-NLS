"""Shared helpers for the button, switch, select and number platforms."""

from homeassistant.helpers.device_registry import DeviceInfo

from .const import DOMAIN

CLIMATE_LEVELS = ["LOW", "MEDIUM", "HIGH"]
DEFAULT_CLIMATE_LEVEL = "MEDIUM"
DEFAULT_CLIMATE_MINUTES = 15

# Kept in hass.data so the pre-climate switch reads what the select/number chose.
DATA_CLIMATE_LEVEL = "climate_level"
DATA_CLIMATE_MINUTES = "climate_minutes"
DATA_CLIMATE_ENDS = "climate_ends"  # datetime the HA-started run should end


def climate_signal(entry):
    """Dispatcher signal sent when the pre-climate end time changes."""
    return f"{DOMAIN}_{entry.entry_id}_climate_ends"


def device_info(vin):
    return DeviceInfo(
        identifiers={(DOMAIN, f"lynk_co_{vin}")},
        manufacturer="Lynk & Co",
        name=f"Lynk & Co {vin}",
    )


def entry_data(hass, entry):
    return hass.data[DOMAIN][entry.entry_id]
