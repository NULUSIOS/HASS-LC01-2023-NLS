"""Pre-climate duration in minutes, remembered across restarts."""

from homeassistant.components.number import NumberMode, RestoreNumber

from .controls_common import (
    DATA_CLIMATE_MINUTES,
    DEFAULT_CLIMATE_MINUTES,
    device_info,
    entry_data,
)


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([ClimateDurationNumber(hass, entry, entry.data.get("vin"))])


class ClimateDurationNumber(RestoreNumber):
    _attr_native_min_value = 1
    _attr_native_max_value = 30
    _attr_native_step = 1
    _attr_native_unit_of_measurement = "min"
    _attr_mode = NumberMode.SLIDER
    _attr_icon = "mdi:timer-outline"

    def __init__(self, hass, entry, vin):
        self._entry = entry
        self._attr_name = "Lynk & Co Pre-climate duration"
        self._attr_unique_id = f"{vin}_climate_minutes"
        self._attr_device_info = device_info(vin)
        self._attr_native_value = DEFAULT_CLIMATE_MINUTES

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        last = await self.async_get_last_number_data()
        if last and last.native_value is not None:
            self._attr_native_value = last.native_value
        entry_data(self.hass, self._entry)[DATA_CLIMATE_MINUTES] = int(self._attr_native_value)

    async def async_set_native_value(self, value: float) -> None:
        self._attr_native_value = value
        entry_data(self.hass, self._entry)[DATA_CLIMATE_MINUTES] = int(value)
        self.async_write_ha_state()
