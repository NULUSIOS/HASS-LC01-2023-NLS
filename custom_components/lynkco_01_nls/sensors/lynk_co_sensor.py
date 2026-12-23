import logging

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from ..const import DOMAIN

_LOGGER = logging.getLogger(__name__)


_D = SensorDeviceClass
_M = SensorStateClass.MEASUREMENT
_T = SensorStateClass.TOTAL_INCREASING

# Units, device classes and scaling for raw API fields, keyed by data path.
# (unit, device_class, state_class, scale)
FIELD_SPECS = {
    "vehicle_record.position.altitude": ("m", _D.DISTANCE, _M, None),
    "vehicle_record.position.latitude": ("°", None, None, None),
    "vehicle_record.position.longitude": ("°", None, None, None),
    "vehicle_record.battery.voltage": ("V", _D.VOLTAGE, _M, 0.1),
    "vehicle_record.battery.chargeLevel": ("%", _D.BATTERY, _M, None),
    "vehicle_record.electricStatus.chargeLevel": ("%", _D.BATTERY, _M, None),
    "vehicle_record.electricStatus.timeToFullyCharged": ("min", _D.DURATION, None, None),
    "vehicle_record.electricStatus.distanceToEmptyOnBatteryOnly": ("km", _D.DISTANCE, _M, None),
    "vehicle_record.fuel.level": ("L", _D.VOLUME_STORAGE, _M, None),
    "vehicle_record.fuel.distanceToEmpty": ("km", _D.DISTANCE, _M, None),
    "vehicle_record.fuel.averageConsumption": ("L/100km", None, _M, None),
    "vehicle_record.fuel.averageConsumptionLatestDrivingCycle": ("L/100km", None, _M, None),
    "vehicle_record.odometer.odometerKm": ("km", _D.DISTANCE, _T, None),
    "vehicle_record.odometer.odometerMile": ("mi", _D.DISTANCE, _T, None),
    "vehicle_record.climate.interiorTemp.temp": ("°C", _D.TEMPERATURE, _M, None),
    "vehicle_record.climate.exteriorTemp.temp": ("°C", _D.TEMPERATURE, _M, None),
    "vehicle_record.trip.avgSpeed": ("km/h", _D.SPEED, _M, None),
    "vehicle_record.trip.avgSpeedLastDrivingCycle": ("km/h", _D.SPEED, _M, None),
    "vehicle_record.trip.tripMeter": ("km", _D.DISTANCE, _T, None),
    "vehicle_record.trip.tripMeter2": ("km", _D.DISTANCE, _T, None),
    "vehicle_record.speed.speed": ("km/h", _D.SPEED, _M, None),
    "vehicle_record.maintenanceStatus.distanceToService": ("km", _D.DISTANCE, _M, None),
    "vehicle_record.maintenanceStatus.daysToService": ("d", _D.DURATION, None, None),
    "vehicle_record.maintenanceStatus.engineHoursToService": ("h", _D.DURATION, None, None),
    "vehicle_record.maintenanceStatus.engineCoolantTemperature": ("°C", _D.TEMPERATURE, _M, None),
}


# The API sends 32-bit floats, so 26.8 can arrive as 26.800001. Every decimal
# value is rounded, except those that need all their digits.
DECIMALS = 2
FULL_PRECISION = {
    "vehicle_record.position.latitude",
    "vehicle_record.position.longitude",
}


def _is_timestamp_path(data_path):
    """Paths ending in updatedAt / vehicleUpdatedAt / *UpdatedAt hold ISO times."""
    return data_path[-1].lower().endswith("updatedat")


class LynkCoSensor(CoordinatorEntity, SensorEntity):
    def __init__(
        self,
        coordinator,
        vin,
        name,
        data_path,
        unit_of_measurement=None,
        state_mapping=None,
        device_class=None,
        state_class=None,
    ):
        super().__init__(coordinator)
        self._vin = vin
        self._name = name
        self._data_path = data_path.split(".")
        self._full_precision = data_path in FULL_PRECISION
        self._state_mapping = state_mapping
        self._scale = None
        spec = FIELD_SPECS.get(data_path)
        if spec:
            unit_of_measurement, spec_class, state_class, self._scale = spec
            device_class = device_class or spec_class
        self._attr_native_unit_of_measurement = unit_of_measurement
        self._attr_state_class = state_class
        if device_class is None and _is_timestamp_path(self._data_path):
            device_class = SensorDeviceClass.TIMESTAMP
        self._attr_device_class = device_class

        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"lynk_co_{self._vin}")},
            manufacturer="Lynk & Co",
            name=f"Lynk & Co {self._vin}",
        )

    @property
    def name(self):
        return self._name

    def _raw_value(self):
        data = self.coordinator.data
        for key in self._data_path:
            if isinstance(data, dict):
                data = data.get(key)
            else:
                return None
        return data

    @property
    def native_value(self):
        data = self._raw_value()
        if data is None:
            return None
        if self._attr_device_class == SensorDeviceClass.TIMESTAMP:
            return dt_util.parse_datetime(str(data))
        if self._state_mapping:
            return self._state_mapping.get(data, data)
        if self._scale is not None and isinstance(data, (int, float)):
            data = data * self._scale
        if isinstance(data, float) and not self._full_precision:
            return round(data, DECIMALS)
        return data

    @property
    def available(self):
        data = self.coordinator.data
        for key in self._data_path:
            if data is not None and key in data:
                data = data[key]
            else:
                _LOGGER.debug(
                    "Data path not found: %s", ".".join(self._data_path)
                )
                return False
        return True

    @property
    def unique_id(self):
        return f"{self._vin}_{self._name}"


class LynkCoVinSensor(CoordinatorEntity, SensorEntity):
    """The car's VIN, as a diagnostic sensor."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:card-account-details-outline"

    def __init__(self, coordinator, vin):
        super().__init__(coordinator)
        self._vin = vin
        self._attr_name = "Lynk & Co VIN"
        self._attr_unique_id = f"{vin}_vin"
        self._attr_native_value = vin
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"lynk_co_{vin}")},
            manufacturer="Lynk & Co",
            name=f"Lynk & Co {vin}",
        )
