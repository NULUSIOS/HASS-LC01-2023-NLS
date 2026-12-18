"""Pre-climate (pre-heating / cooling) switch."""

from homeassistant.components.switch import SwitchEntity
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import (
    COORDINATOR,
    DATA_EXPECTED_STATE,
    DOMAIN,
    EXPECTED_STATE_CLIMATE_OFF,
    EXPECTED_STATE_CLIMATE_ON,
)
from .controls_common import (
    DATA_CLIMATE_LEVEL,
    DATA_CLIMATE_MINUTES,
    DEFAULT_CLIMATE_LEVEL,
    DEFAULT_CLIMATE_MINUTES,
    device_info,
    entry_data,
)
from .remote_control_manager import start_climate, stop_climate


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id][COORDINATOR]
    async_add_entities([PreClimateSwitch(hass, entry, coordinator, entry.data.get("vin"))])


class PreClimateSwitch(CoordinatorEntity, SwitchEntity):
    """On/off reflects what the car reports; turning on uses the level and
    duration chosen in the Pre-climate level / duration entities."""

    _attr_icon = "mdi:car-defrost-front"

    def __init__(self, hass, entry, coordinator, vin):
        super().__init__(coordinator)
        self._entry = entry
        self._vin = vin
        self._attr_name = "Lynk & Co Pre-climate"
        self._attr_unique_id = f"{vin}_preclimate_switch"
        self._attr_device_info = device_info(vin)

    @property
    def is_on(self):
        data = self.coordinator.data or {}
        value = data.get("vehicle_shadow", {}).get("vcs", {}).get("preclimateActive")
        return None if value is None else bool(value)

    async def _expect(self, state):
        monitor = entry_data(self.hass, self._entry).get(DATA_EXPECTED_STATE)
        if monitor is not None:
            await monitor.expect_state(state, self.hass, self._entry)

    async def async_turn_on(self, **kwargs) -> None:
        data = entry_data(self.hass, self._entry)
        level = data.get(DATA_CLIMATE_LEVEL, DEFAULT_CLIMATE_LEVEL)
        minutes = data.get(DATA_CLIMATE_MINUTES, DEFAULT_CLIMATE_MINUTES)
        await self._expect(EXPECTED_STATE_CLIMATE_ON)
        await start_climate(self.hass, self._vin, level, minutes)

    async def async_turn_off(self, **kwargs) -> None:
        await self._expect(EXPECTED_STATE_CLIMATE_OFF)
        await stop_climate(self.hass, self._vin)
