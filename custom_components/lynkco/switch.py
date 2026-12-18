"""Pre-climate (pre-heating / cooling) switch."""

from datetime import timedelta
import logging

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import callback
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import async_call_later
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .const import (
    COORDINATOR,
    DATA_EXPECTED_STATE,
    DATA_IS_FORCE_UPDATE,
    DOMAIN,
    EXPECTED_STATE_CLIMATE_OFF,
    EXPECTED_STATE_CLIMATE_ON,
    EXPECTED_STATE_ENGINE_OFF,
    EXPECTED_STATE_ENGINE_ON,
)
from .controls_common import (
    DATA_CLIMATE_ENDS,
    DATA_CLIMATE_LEVEL,
    DATA_CLIMATE_MINUTES,
    DEFAULT_CLIMATE_LEVEL,
    DEFAULT_CLIMATE_MINUTES,
    climate_signal,
    device_info,
    entry_data,
)
from .remote_control_manager import (
    start_climate,
    start_engine,
    stop_climate,
    stop_engine,
)

_LOGGER = logging.getLogger(__name__)

# How long to show the requested state while waiting for the car to confirm.
PENDING_TIMEOUT = timedelta(minutes=3)
# Re-read the car this long after a timed run should have ended.
END_CHECK_DELAY = timedelta(seconds=5)


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id][COORDINATOR]
    vin = entry.data.get("vin")
    async_add_entities(
        [
            PreClimateSwitch(hass, entry, coordinator, vin),
            RemoteEngineSwitch(hass, entry, coordinator, vin),
        ]
    )


class _PendingMixin:
    """Show the requested state until the car confirms it, or PENDING_TIMEOUT."""

    _pending = None
    _cancel_pending_redraw = None

    def _set_pending(self, target):
        if self._cancel_pending_redraw:
            self._cancel_pending_redraw()
            self._cancel_pending_redraw = None
        self._pending = None if target is None else (target, dt_util.utcnow())
        if target is not None:
            self._cancel_pending_redraw = async_call_later(
                self.hass, PENDING_TIMEOUT.total_seconds() + 1, self._pending_expired
            )
        self.async_write_ha_state()

    async def async_will_remove_from_hass(self):
        if self._cancel_pending_redraw:
            self._cancel_pending_redraw()
            self._cancel_pending_redraw = None
        await super().async_will_remove_from_hass()

    @callback
    def _pending_expired(self, _now):
        self._cancel_pending_redraw = None
        self.async_write_ha_state()


class PreClimateSwitch(_PendingMixin, CoordinatorEntity, SwitchEntity):
    """On/off follows the car. After a command the requested state is shown
    until the car confirms it (max 3 min), so the switch doesn't flip back and
    forth while the car catches up. A run started here ends after the chosen
    duration; the end time is published for the countdown sensor and the car
    is re-read just after it."""

    _attr_icon = "mdi:car-defrost-front"

    def __init__(self, hass, entry, coordinator, vin):
        super().__init__(coordinator)
        self._entry = entry
        self._vin = vin
        self._attr_name = "Lynk & Co Pre-climate"
        self._attr_unique_id = f"{vin}_preclimate_switch"
        self._attr_device_info = device_info(vin)
        self._cancel_end_check = None

    def _reported(self):
        data = self.coordinator.data or {}
        value = data.get("vehicle_shadow", {}).get("vcs", {}).get("preclimateActive")
        return None if value is None else bool(value)

    @property
    def is_on(self):
        reported = self._reported()
        if self._pending is not None:
            target, since = self._pending
            if reported == target or dt_util.utcnow() - since > PENDING_TIMEOUT:
                self._pending = None
            else:
                return target
        return reported

    @callback
    def _handle_coordinator_update(self) -> None:
        if self._reported() is False and self._pending is None:
            self._set_end(None)
        super()._handle_coordinator_update()

    def _set_end(self, ends):
        data = entry_data(self.hass, self._entry)
        if data.get(DATA_CLIMATE_ENDS) == ends:
            return
        data[DATA_CLIMATE_ENDS] = ends
        async_dispatcher_send(self.hass, climate_signal(self._entry))
        if self._cancel_end_check:
            self._cancel_end_check()
            self._cancel_end_check = None
        if ends is not None:
            delay = (ends - dt_util.utcnow() + END_CHECK_DELAY).total_seconds()
            self._cancel_end_check = async_call_later(
                self.hass, max(delay, 1), self._end_check
            )

    async def _end_check(self, _now):
        """The chosen duration is over. The car doesn't always honour the
        duration it was sent, so if it still reports pre-climate on, stop it."""
        self._cancel_end_check = None
        entry_data(self.hass, self._entry)[DATA_IS_FORCE_UPDATE] = True
        await self.coordinator.async_refresh()
        if self._reported() is not False:
            _LOGGER.info("Pre-climate still on after its duration, sending stop")
            self._set_pending(False)
            await self._expect(EXPECTED_STATE_CLIMATE_OFF)
            try:
                await stop_climate(self.hass, self._vin)
            except Exception:
                self._set_pending(None)
                raise
        self._set_end(None)

    async def async_will_remove_from_hass(self):
        if self._cancel_end_check:
            self._cancel_end_check()
        await super().async_will_remove_from_hass()

    async def _expect(self, state):
        monitor = entry_data(self.hass, self._entry).get(DATA_EXPECTED_STATE)
        if monitor is not None:
            await monitor.expect_state(state, self.hass, self._entry)

    async def async_turn_on(self, **kwargs) -> None:
        data = entry_data(self.hass, self._entry)
        level = data.get(DATA_CLIMATE_LEVEL, DEFAULT_CLIMATE_LEVEL)
        minutes = data.get(DATA_CLIMATE_MINUTES, DEFAULT_CLIMATE_MINUTES)
        self._set_pending(True)
        await self._expect(EXPECTED_STATE_CLIMATE_ON)
        try:
            await start_climate(self.hass, self._vin, level, minutes)
        except Exception:
            self._set_pending(None)  # command not sent: show the car's real state again
            raise
        self._set_end(dt_util.utcnow() + timedelta(minutes=minutes))

    async def async_turn_off(self, **kwargs) -> None:
        self._set_pending(False)
        self._set_end(None)
        await self._expect(EXPECTED_STATE_CLIMATE_OFF)
        try:
            await stop_climate(self.hass, self._vin)
        except Exception:
            self._set_pending(None)  # command not sent: show the car's real state again
            raise


class RemoteEngineSwitch(_PendingMixin, CoordinatorEntity, SwitchEntity):
    """Remote engine start / stop. Disabled by default: enable it under the
    integration's entities if you want it. Runs for the Pre-climate duration.
    Like every command, it is refused while the car is driving."""

    _attr_icon = "mdi:engine"
    _attr_entity_registry_enabled_default = False

    def __init__(self, hass, entry, coordinator, vin):
        super().__init__(coordinator)
        self._entry = entry
        self._vin = vin
        self._attr_name = "Lynk & Co Remote engine"
        self._attr_unique_id = f"{vin}_remote_engine_switch"
        self._attr_device_info = device_info(vin)

    def _reported(self):
        data = self.coordinator.data or {}
        value = data.get("vehicle_shadow", {}).get("bvs", {}).get("engineStatus")
        if value == "ENGINE_RUNNING":
            return True
        if value == "ENGINE_OFF":
            return False
        return None

    @property
    def is_on(self):
        reported = self._reported()
        if self._pending is not None:
            target, since = self._pending
            if reported == target or dt_util.utcnow() - since > PENDING_TIMEOUT:
                self._pending = None
            else:
                return target
        return reported

    async def _expect(self, state):
        monitor = entry_data(self.hass, self._entry).get(DATA_EXPECTED_STATE)
        if monitor is not None:
            await monitor.expect_state(state, self.hass, self._entry)

    async def async_turn_on(self, **kwargs) -> None:
        minutes = entry_data(self.hass, self._entry).get(
            DATA_CLIMATE_MINUTES, DEFAULT_CLIMATE_MINUTES
        )
        self._set_pending(True)
        await self._expect(EXPECTED_STATE_ENGINE_ON)
        try:
            await start_engine(self.hass, self._vin, minutes)
        except Exception:
            self._set_pending(None)  # command not sent: show the car's real state again
            raise

    async def async_turn_off(self, **kwargs) -> None:
        self._set_pending(False)
        await self._expect(EXPECTED_STATE_ENGINE_OFF)
        try:
            await stop_engine(self.hass, self._vin)
        except Exception:
            self._set_pending(None)  # command not sent: show the car's real state again
            raise
