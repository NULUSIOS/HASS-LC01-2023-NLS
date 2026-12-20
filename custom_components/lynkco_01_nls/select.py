"""Pre-climate level, remembered across restarts."""

from homeassistant.components.select import SelectEntity
from homeassistant.helpers.restore_state import RestoreEntity

from .controls_common import (
    CLIMATE_LEVELS,
    DATA_CLIMATE_LEVEL,
    DEFAULT_CLIMATE_LEVEL,
    device_info,
    entry_data,
)


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([ClimateLevelSelect(hass, entry, entry.data.get("vin"))])


class ClimateLevelSelect(SelectEntity, RestoreEntity):
    """Under testing: the API accepts a level, but it is not yet confirmed that
    the car uses it (the official app always runs at 22 °C)."""

    _attr_options = [level.lower() for level in CLIMATE_LEVELS]
    _attr_icon = "mdi:thermometer-lines"

    def __init__(self, hass, entry, vin):
        self._entry = entry
        self._attr_name = "Lynk & Co Pre-climate level (testing)"
        self._attr_unique_id = f"{vin}_climate_level"
        self._attr_device_info = device_info(vin)
        self._attr_current_option = DEFAULT_CLIMATE_LEVEL.lower()
        self._attr_extra_state_attributes = {
            "note": "Under testing: not yet confirmed that the car uses this level."
        }

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        last = await self.async_get_last_state()
        if last and last.state in self._attr_options:
            self._attr_current_option = last.state
        entry_data(self.hass, self._entry)[DATA_CLIMATE_LEVEL] = self._attr_current_option.upper()

    async def async_select_option(self, option: str) -> None:
        self._attr_current_option = option
        entry_data(self.hass, self._entry)[DATA_CLIMATE_LEVEL] = option.upper()
        self.async_write_ha_state()
