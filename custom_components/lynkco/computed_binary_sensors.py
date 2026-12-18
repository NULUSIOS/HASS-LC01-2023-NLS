"""Binary sensors derived from several data points (open, stale, bulb fault...)."""

from datetime import timedelta

from homeassistant.config_entries import SOURCE_REAUTH
from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .const import (
    CONFIG_CHARGE_BELOW_PERCENT,
    CONFIG_SERVICE_DUE_DAYS,
    CONFIG_SERVICE_DUE_KM,
    CONFIG_STALE_HOURS,
    DEFAULT_CHARGE_BELOW_PERCENT,
    DEFAULT_SERVICE_DUE_DAYS,
    DEFAULT_SERVICE_DUE_KM,
    DEFAULT_STALE_HOURS,
    DATA_AUTH_FAILED,
    DOMAIN,
)

UNKNOWN_MARKERS = ("UNKNOWN", "UNSPECIFIED", "NO_INFO")

# Shadow fields that must be known for door/window state to be trusted.
STATUS_PATHS = (
    "vehicle_shadow.vls.doorLocksStatus",
    "vehicle_shadow.vls.trunkOpenStatus",
    "vehicle_shadow.vls.windowStatusDriver",
    "vehicle_shadow.vls.windowStatusDriverRear",
    "vehicle_shadow.vls.windowStatusPassenger",
    "vehicle_shadow.vls.windowStatusPassengerRear",
    "vehicle_shadow.vls.sunroofOpenStatus",
    "vehicle_shadow.bvs.engineStatus",
)

DOOR_PATHS = (
    "vehicle_shadow.vls.doorOpenStatusDriver",
    "vehicle_shadow.vls.doorOpenStatusDriverRear",
    "vehicle_shadow.vls.doorOpenStatusPassenger",
    "vehicle_shadow.vls.doorOpenStatusPassengerRear",
)

WINDOW_PATHS = (
    "vehicle_shadow.vls.windowStatusDriver",
    "vehicle_shadow.vls.windowStatusDriverRear",
    "vehicle_shadow.vls.windowStatusPassenger",
    "vehicle_shadow.vls.windowStatusPassengerRear",
)

BULB_KEYS = (
    "fogFrontAny",
    "fogRearAny",
    "highBeamAny",
    "leftTurnAny",
    "lowBeamAny",
    "multiple",
    "positionAny",
    "rightTurnAny",
    "stopAny",
)


def get_path(data, path):
    for key in path.split("."):
        if not isinstance(data, dict):
            return None
        data = data.get(key)
    return data


def to_float(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


class LynkCoComputedBinarySensor(CoordinatorEntity, BinarySensorEntity):
    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    def __init__(self, coordinator, entry, vin, key, name, icon=None):
        super().__init__(coordinator)
        self._entry = entry
        self._vin = vin
        self._attr_name = f"Lynk & Co {name}"
        self._attr_unique_id = f"{vin}_{key}"
        self._attr_icon = icon
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"lynk_co_{vin}")},
            manufacturer="Lynk & Co",
            name=f"Lynk & Co {vin}",
        )

    @callback
    def _async_tick(self, _now):
        """Re-evaluate time-based state; runs in the event loop."""
        self.async_write_ha_state()

    def _option(self, key, default):
        return self._entry.options.get(key, default)

    def _get(self, path):
        return get_path(self.coordinator.data, path)

    def _is_parked(self):
        return self._get("vehicle_shadow.bvs.engineStatus") == "ENGINE_OFF"

    def _is_stale(self):
        """True when HA has no fresh, known door/window data from the car."""
        data = self.coordinator.data
        if not data:
            return True
        last = dt_util.parse_datetime(str(self._get("vehicle_record.updatedAt") or ""))
        hours = self._option(CONFIG_STALE_HOURS, DEFAULT_STALE_HOURS)
        if last is None or dt_util.utcnow() - last >= timedelta(hours=hours):
            return True
        for path in STATUS_PATHS:
            value = self._get(path)
            if value is None or any(m in str(value) for m in UNKNOWN_MARKERS):
                return True
        return False


class DataStaleSensor(LynkCoComputedBinarySensor):
    """On when the car's data is old or unknown. Re-checked every 5 minutes."""

    def __init__(self, coordinator, entry, vin):
        super().__init__(coordinator, entry, vin, "data_stale", "Data stale", "mdi:cloud-alert")

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.async_on_remove(
            async_track_time_interval(
                self.hass, self._async_tick, timedelta(minutes=5)
            )
        )

    @property
    def available(self):
        return True

    @property
    def is_on(self):
        return self._is_stale()


class OpenSensor(LynkCoComputedBinarySensor):
    """On when the parked car is unlocked or anything is open.

    Unavailable while the data is stale, so old or unknown data never reads as open.
    """

    def __init__(self, coordinator, entry, vin):
        super().__init__(coordinator, entry, vin, "open", "Open", "mdi:car-door")

    @property
    def available(self):
        return super().available and not self._is_stale()

    @property
    def is_on(self):
        if not self._is_parked():
            return False
        if self._get("vehicle_shadow.vls.doorLocksStatus") not in (
            "DOOR_LOCKS_STATUS_LOCKED",
            "DOOR_LOCKS_STATUS_SAFE_LOCKED",
        ):
            return True
        if self._get("vehicle_shadow.vls.trunkOpenStatus") != "TRUNK_OPEN_STATUS_CLOSED":
            return True
        if self._get("vehicle_shadow.vls.sunroofOpenStatus") != "SUNROOF_CLOSED":
            return True
        if any(self._get(p) != "WINDOW_CLOSED" for p in WINDOW_PATHS):
            return True
        if any(
            self._get(p) not in (None, "DOOR_OPEN_STATUS_CLOSED") for p in DOOR_PATHS
        ):
            return True
        return False


class BulbFaultSensor(LynkCoComputedBinarySensor):
    def __init__(self, coordinator, entry, vin):
        super().__init__(coordinator, entry, vin, "bulb_fault", "Bulb fault", "mdi:car-light-alert")

    @property
    def is_on(self):
        bulbs = self._get("vehicle_shadow.vms.bulbStatus") or {}
        if not self._is_parked():
            return False
        return any(
            bulbs.get(key) not in (None, "BULB_STATUS_NO_FAULT") for key in BULB_KEYS
        )


class ServiceDueSoonSensor(LynkCoComputedBinarySensor):
    def __init__(self, coordinator, entry, vin):
        super().__init__(coordinator, entry, vin, "service_due_soon", "Service due soon", "mdi:car-wrench")

    @property
    def is_on(self):
        km = to_float(self._get("vehicle_record.maintenanceStatus.distanceToService"))
        days = to_float(self._get("vehicle_record.maintenanceStatus.daysToService"))
        if km is None and days is None:
            return None
        return (km is not None and km < self._option(CONFIG_SERVICE_DUE_KM, DEFAULT_SERVICE_DUE_KM)) or (
            days is not None and days < self._option(CONFIG_SERVICE_DUE_DAYS, DEFAULT_SERVICE_DUE_DAYS)
        )


class NeedsChargingSensor(LynkCoComputedBinarySensor):
    def __init__(self, coordinator, entry, vin):
        super().__init__(coordinator, entry, vin, "needs_charging", "Needs charging", "mdi:battery-charging-low")

    @property
    def is_on(self):
        level = to_float(self._get("vehicle_record.electricStatus.chargeLevel"))
        if level is None:
            return None
        below = self._option(CONFIG_CHARGE_BELOW_PERCENT, DEFAULT_CHARGE_BELOW_PERCENT)
        idle = (
            self._get("vehicle_shadow.evs.chargerStatusData.chargerState")
            == "CHARGER_STATE_IDLE"
        )
        return level < below and idle and self._is_parked()


class LoginRequiredSensor(LynkCoComputedBinarySensor):
    """On when the Lynk & Co login has expired and a re-login is needed.

    Home Assistant also shows a "Reconfigure" notice for the integration; this
    sensor makes the same state usable on dashboards and in automations.
    """

    def __init__(self, coordinator, entry, vin):
        super().__init__(coordinator, entry, vin, "login_required", "Login required", "mdi:account-key")

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.async_on_remove(
            async_track_time_interval(
                self.hass, self._async_tick, timedelta(minutes=1)
            )
        )

    @property
    def available(self):
        return True

    @property
    def is_on(self):
        if self.hass.data.get(DOMAIN, {}).get(DATA_AUTH_FAILED):
            return True
        return bool(self._entry.async_get_active_flows(self.hass, {SOURCE_REAUTH}))


def create_computed_binary_sensors(coordinator, entry, vin):
    return [
        cls(coordinator, entry, vin)
        for cls in (
            DataStaleSensor,
            OpenSensor,
            BulbFaultSensor,
            ServiceDueSoonSensor,
            NeedsChargingSensor,
            LoginRequiredSensor,
        )
    ]
