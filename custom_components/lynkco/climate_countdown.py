"""'Pre-climate ends' timestamp sensor: a countdown for runs started from HA."""

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.helpers.dispatcher import async_dispatcher_connect

from .controls_common import DATA_CLIMATE_ENDS, climate_signal, device_info, entry_data


class PreClimateEndsSensor(SensorEntity):
    """When the current pre-climate run ends (unknown when none is running,
    or when it was started from the app). Dashboards show it as 'in 12 minutes'."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_icon = "mdi:timer-sand"
    _attr_should_poll = False

    def __init__(self, hass, entry, vin):
        self._entry = entry
        self._attr_name = "Lynk & Co Pre-climate ends"
        self._attr_unique_id = f"{vin}_climate_ends"
        self._attr_device_info = device_info(vin)

    async def async_added_to_hass(self):
        self.async_on_remove(
            async_dispatcher_connect(
                self.hass, climate_signal(self._entry), self.async_write_ha_state
            )
        )

    @property
    def native_value(self):
        return entry_data(self.hass, self._entry).get(DATA_CLIMATE_ENDS)
