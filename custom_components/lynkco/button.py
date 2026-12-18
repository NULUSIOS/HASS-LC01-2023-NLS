"""Buttons: flash lights, honk, honk and flash, refresh data."""

from homeassistant.components.button import ButtonEntity

from .const import COORDINATOR, DOMAIN
from .controls_common import device_info
from .remote_control_manager import (
    force_update_data,
    start_flash_lights,
    start_honk,
    start_honk_flash,
)


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id][COORDINATOR]
    vin = entry.data.get("vin")
    async_add_entities(
        [
            LynkCoButton(hass, entry, vin, "flash_lights", "Flash lights", "mdi:car-light-high",
                         lambda: start_flash_lights(hass, vin)),
            LynkCoButton(hass, entry, vin, "honk", "Honk", "mdi:bullhorn",
                         lambda: start_honk(hass, vin)),
            LynkCoButton(hass, entry, vin, "honk_flash", "Honk and flash", "mdi:car-search",
                         lambda: start_honk_flash(hass, vin)),
            LynkCoButton(hass, entry, vin, "refresh_data", "Refresh data", "mdi:refresh",
                         lambda: force_update_data(hass, entry)),
        ]
    )


class LynkCoButton(ButtonEntity):
    def __init__(self, hass, entry, vin, key, name, icon, action):
        self._action = action
        self._attr_name = f"Lynk & Co {name}"
        self._attr_unique_id = f"{vin}_button_{key}"
        self._attr_icon = icon
        self._attr_device_info = device_info(vin)

    async def async_press(self) -> None:
        await self._action()
