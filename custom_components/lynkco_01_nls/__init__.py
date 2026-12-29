import asyncio
from datetime import datetime, timedelta
import logging

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.const import ATTR_CONFIG_ENTRY_ID
from homeassistant.core import HomeAssistant, ServiceCall, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as config_validation
from homeassistant.helpers.debounce import Debouncer
from homeassistant.helpers.device_registry import DeviceEntry
from homeassistant.helpers.entity_registry import (
    async_entries_for_device,
    async_get as async_get_entity_registry,
)
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import (
    CONFIG_DARK_HOURS_END,
    CONFIG_DARK_HOURS_START,
    CONFIG_SCAN_INTERVAL_KEY,
    CONFIG_VIN_KEY,
    COORDINATOR,
    DATA_EXPECTED_STATE,
    DATA_IS_FORCE_UPDATE,
    DATA_STORED_DATA,
    DOMAIN,
    EXPECTED_STATE_CLIMATE_OFF,
    EXPECTED_STATE_CLIMATE_ON,
    EXPECTED_STATE_ENGINE_OFF,
    EXPECTED_STATE_ENGINE_ON,
    EXPECTED_STATE_LOCKED,
    EXPECTED_STATE_UNLOCKED,
    SERVICE_FORCE_UPDATE_KEY,
    SERVICE_LOCK_DOORS_KEY,
    SERVICE_REFRESH_TOKENS_KEY,
    SERVICE_START_CLIMATE_KEY,
    SERVICE_START_ENGINE_KEY,
    SERVICE_START_FLASHLIGHT_KEY,
    SERVICE_START_HONK_FLASH_KEY,
    SERVICE_START_HONK_KEY,
    SERVICE_STOP_CLIMATE_KEY,
    SERVICE_STOP_ENGINE_KEY,
    SERVICE_STOP_FLASHLIGHT_KEY,
    SERVICE_STOP_HONK_KEY,
    SERVICE_UNLOCK_DOORS_KEY,
)
from .data_fetcher import (
    async_fetch_vehicle_address_data,
    async_fetch_vehicle_record_data,
    async_fetch_vehicle_shadow_data,
)
from .expected_state_monitor import ExpectedStateMonitor
from .remote_control_manager import (
    force_update_data,
    lock_doors,
    start_climate,
    start_engine,
    start_flash_lights,
    start_honk,
    start_honk_flash,
    stop_climate,
    stop_engine,
    stop_flash_lights,
    stop_honk,
    unlock_doors,
)
from .car_image import async_load_image_version, async_remove_image
from .migration import async_finish_legacy_import
from .token_manager import refresh_tokens

_LOGGER = logging.getLogger(__name__)
CONFIG_SCHEMA = vol.Schema(
    {DOMAIN: config_validation.empty_config_schema(DOMAIN)}, extra=vol.ALLOW_EXTRA
)


async def async_setup(hass: HomeAssistant, config: dict):
    """Set up the component."""
    register_services(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry):
    """Set up a configuration entry."""
    if DOMAIN not in hass.data:
        hass.data[DOMAIN] = {}

    # A car imported from the old `lynkco` domain: move its device and entities
    # (same entity IDs) before this entry creates any entity.
    await async_finish_legacy_import(hass, entry)
    await async_load_image_version(hass, entry.entry_id)

    expected_state_monitor = ExpectedStateMonitor()
    hass.data[DOMAIN][entry.entry_id] = {
        DATA_IS_FORCE_UPDATE: False,
        DATA_STORED_DATA: {},
        CONFIG_VIN_KEY: entry.data.get(CONFIG_VIN_KEY),
        DATA_EXPECTED_STATE: expected_state_monitor,
    }

    try:
        await setup_data_coordinator(hass, entry)
    except BaseException:
        # Leave nothing behind, so Home Assistant's next attempt starts clean.
        hass.data[DOMAIN].pop(entry.entry_id, None)
        raise

    entry.async_on_unload(entry.add_update_listener(options_update_listener))
    await setup_platforms(hass, entry)

    return True


async def options_update_listener(hass: HomeAssistant, entry: ConfigEntry):
    """Handle options update."""

    update_interval_minutes = max(60, entry.options.get(CONFIG_SCAN_INTERVAL_KEY, 240))
    _LOGGER.debug(f"Will update every: {update_interval_minutes} min")

    # Retrieve and update the coordinator's interval
    coordinator = hass.data[DOMAIN][entry.entry_id][COORDINATOR]
    coordinator.update_interval = timedelta(minutes=update_interval_minutes)
    await coordinator.async_refresh()


def _entry_for_call(hass: HomeAssistant, call: ServiceCall) -> ConfigEntry:
    """Return the car a service call is for.

    The car field may be left empty only while there is a single car, so a
    command can never reach the wrong one.
    """
    entry_id = call.data.get(ATTR_CONFIG_ENTRY_ID)
    if entry_id:
        entry = hass.config_entries.async_get_entry(entry_id)
        if entry is None or entry.domain != DOMAIN:
            raise ServiceValidationError(f"No Lynk & Co car found with ID {entry_id}.")
    else:
        # Count cars that are not loaded too: with two cars and one of them
        # down, guessing would still be a guess.
        entries = hass.config_entries.async_entries(
            DOMAIN, include_ignore=False, include_disabled=False
        )
        if not entries:
            raise ServiceValidationError("No Lynk & Co car is set up.")
        if len(entries) > 1:
            raise ServiceValidationError(
                "There is more than one car: choose which one in the Car field "
                f"({ATTR_CONFIG_ENTRY_ID})."
            )
        entry = entries[0]
    if entry.state is not ConfigEntryState.LOADED:
        raise ServiceValidationError(f"{entry.title} is not ready.")
    return entry


@callback
def register_services(hass: HomeAssistant) -> None:
    """Register the integration's services, once for all cars."""

    def car(call: ServiceCall):
        entry = _entry_for_call(hass, call)
        data = hass.data[DOMAIN][entry.entry_id]
        return entry, data[CONFIG_VIN_KEY], data[DATA_EXPECTED_STATE]

    async def refresh_tokens_service(call: ServiceCall):
        await refresh_tokens(hass)  # one login, shared by all cars

    async def force_update_data_service(call: ServiceCall):
        await force_update_data(hass, _entry_for_call(hass, call))

    async def start_climate_service(call: ServiceCall):
        entry, vin, monitor = car(call)
        level = call.data.get("climate_level", "MEDIUM").upper()
        duration = call.data.get("duration_in_minutes", 15)
        await monitor.expect_state(EXPECTED_STATE_CLIMATE_ON, hass, entry)
        await start_climate(hass, vin, level, duration)

    async def start_engine_service(call: ServiceCall):
        entry, vin, monitor = car(call)
        await monitor.expect_state(EXPECTED_STATE_ENGINE_ON, hass, entry)
        await start_engine(hass, vin, call.data.get("duration_in_minutes", 15))

    def command(send, expected_state=None):
        """Build a handler for a command that needs only the car."""

        async def handler(call: ServiceCall):
            entry, vin, monitor = car(call)
            if expected_state is not None:
                await monitor.expect_state(expected_state, hass, entry)
            await send(hass, vin)

        return handler

    handlers = {
        SERVICE_REFRESH_TOKENS_KEY: refresh_tokens_service,
        SERVICE_FORCE_UPDATE_KEY: force_update_data_service,
        SERVICE_START_CLIMATE_KEY: start_climate_service,
        SERVICE_STOP_CLIMATE_KEY: command(stop_climate, EXPECTED_STATE_CLIMATE_OFF),
        SERVICE_LOCK_DOORS_KEY: command(lock_doors, EXPECTED_STATE_LOCKED),
        SERVICE_UNLOCK_DOORS_KEY: command(unlock_doors, EXPECTED_STATE_UNLOCKED),
        SERVICE_START_FLASHLIGHT_KEY: command(start_flash_lights),
        SERVICE_STOP_FLASHLIGHT_KEY: command(stop_flash_lights),
        SERVICE_START_HONK_KEY: command(start_honk),
        SERVICE_START_HONK_FLASH_KEY: command(start_honk_flash),
        SERVICE_STOP_HONK_KEY: command(stop_honk),
        SERVICE_START_ENGINE_KEY: start_engine_service,
        SERVICE_STOP_ENGINE_KEY: command(stop_engine, EXPECTED_STATE_ENGINE_OFF),
    }
    for name, handler in handlers.items():
        hass.services.async_register(DOMAIN, name, handler)


async def setup_data_coordinator(hass: HomeAssistant, entry: ConfigEntry):
    update_interval_minutes = max(60, entry.options.get(CONFIG_SCAN_INTERVAL_KEY, 240))
    _LOGGER.debug(f"Will update every: {update_interval_minutes} min")
    """Setup the data update coordinator."""
    coordinator = DataUpdateCoordinator(
        hass,
        _LOGGER,
        name=f"{DOMAIN}_{entry.entry_id}_vehicle_data",
        update_method=lambda: update_data(hass, entry),
        update_interval=timedelta(minutes=update_interval_minutes),
        request_refresh_debouncer=Debouncer(hass, _LOGGER, cooldown=10, immediate=True),
    )

    if entry.entry_id in hass.data[DOMAIN]:
        hass.data[DOMAIN][entry.entry_id][COORDINATOR] = coordinator
    else:
        _LOGGER.error(
            f"Failed to set coordinator for entry {entry.entry_id}, with {DOMAIN} in {hass.data[DOMAIN]}"
        )

    await coordinator.async_config_entry_first_refresh()


async def update_data(hass: HomeAssistant, entry: ConfigEntry):
    """Update vehicle data."""
    vin = hass.data[DOMAIN][entry.entry_id][CONFIG_VIN_KEY]
    is_force_update = hass.data[DOMAIN][entry.entry_id][DATA_IS_FORCE_UPDATE]
    hass.data[DOMAIN][entry.entry_id][DATA_IS_FORCE_UPDATE] = False
    combined_data = hass.data[DOMAIN][entry.entry_id].get(DATA_STORED_DATA, {})
    dark_hours_start = int(entry.options.get(CONFIG_DARK_HOURS_START, 1))
    dark_hours_end = int(entry.options.get(CONFIG_DARK_HOURS_END, 4))
    if not vin:
        _LOGGER.error("Missing VIN for vehicle data update.")
        raise UpdateFailed("Missing VIN.")
    now = datetime.now()
    is_interval_spanning_two_days = dark_hours_end < dark_hours_start
    is_current_time_in_dark_hours = (
        is_interval_spanning_two_days
        and (now.hour >= dark_hours_start or now.hour < dark_hours_end)
    ) or (
        not is_interval_spanning_two_days
        and dark_hours_start <= now.hour < dark_hours_end
    )
    # Dark hours only skip *repeat* polls. With no data yet (HA just started or
    # the integration was reloaded) fetch anyway, or every entity stays
    # unavailable until the dark hours end.
    if not is_force_update and is_current_time_in_dark_hours and combined_data:
        _LOGGER.debug("Skipping automatic update due to time restrictions.")
        return combined_data

    record, shadow = await asyncio.gather(
        async_fetch_vehicle_record_data(hass, vin),
        async_fetch_vehicle_shadow_data(hass, vin),
    )
    latitude = None
    longitude = None

    if not record:
        _LOGGER.error("Failed to fetch vehicle record data.")
        return combined_data
    else:
        combined_data["vehicle_record"] = record
        if isinstance(record, dict):
            position = record.get("position")
            if isinstance(position, dict):
                latitude = position.get("latitude")
                longitude = position.get("longitude")

    if not shadow:
        _LOGGER.error("Failed to fetch vehicle shadow data.")
        return combined_data
    else:
        combined_data["vehicle_shadow"] = shadow

    address = "Unavailable"
    address_raw = "Unavailable"
    if latitude is not None and longitude is not None:
        address_response = await async_fetch_vehicle_address_data(
            hass, vin, latitude, longitude
        )
        if (
            isinstance(address_response, dict)
            and "addressComponents" in address_response
        ):
            address = parse_address(address_response)
            address_data = address_response["addressComponents"]
            address_raw = ", ".join(component["longName"] for component in address_data)
    else:
        _LOGGER.error("Latitude or longitude not available for address lookup.")

    combined_data["vehicle_address"] = address
    combined_data["vehicle_address_raw"] = address_raw
    hass.data[DOMAIN][entry.entry_id][DATA_STORED_DATA] = combined_data
    return combined_data


def parse_address(address_response):
    # Define the types of address components you are interested in
    desired_types = {
        "street_name": ["route", "street", "road"],  # Street name variations
        "street_number": ["street_number"],  # Street number
        "city": [
            "postal_town",
            "locality",
            "administrative_area_level_2",
        ],  # City variations
    }

    street_name, street_number, city = "", "", ""

    for component in address_response["addressComponents"]:
        for comp_type in component["types"]:
            if comp_type in desired_types["street_name"]:
                street_name = component["longName"]
            elif comp_type in desired_types["street_number"]:
                street_number = component["longName"]
            elif comp_type in desired_types["city"]:
                city = component["longName"]
            if street_name or street_number or city:
                break

    street_address = f"{street_name} {street_number}".strip()
    formatted_address = ", ".join(filter(None, [street_address, city]))

    return formatted_address


async def async_remove_config_entry_device(
    hass: HomeAssistant, config_entry: ConfigEntry, device_entry: DeviceEntry
) -> bool:
    """Determine if the device can be safely removed."""
    entity_registry = async_get_entity_registry(hass)

    # Get all entities associated with this device
    entries = async_entries_for_device(
        entity_registry, device_entry.id, include_disabled_entities=True
    )

    # Filter entities that belong to this config entry
    entries = [
        entry for entry in entries if entry.config_entry_id == config_entry.entry_id
    ]

    if entries:
        _LOGGER.debug(
            f"Cannot remove device {device_entry.id} because it has entities: {entries}"
        )
        return False

    _LOGGER.debug(f"Device {device_entry.id} can be safely removed")
    return True


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Delete the car's photo when the car is removed."""
    await async_remove_image(hass, entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry):
    """Unload a configuration entry."""
    platforms = ["sensor", "binary_sensor", "lock", "device_tracker", "button", "switch", "select", "number"]
    unload_ok = await hass.config_entries.async_unload_platforms(entry, platforms)
    if unload_ok:
        # Clean up integration data
        hass.data[DOMAIN].pop(entry.entry_id)
        _LOGGER.debug(f"Unloaded entry {entry.entry_id}")
    else:
        _LOGGER.error(f"Failed to unload entry {entry.entry_id}")
    return unload_ok


async def setup_platforms(hass: HomeAssistant, entry: ConfigEntry):
    """Setup platforms like sensor, lock, etc."""
    platforms = ["sensor", "binary_sensor", "lock", "device_tracker", "button", "switch", "select", "number"]
    await hass.config_entries.async_forward_entry_setups(entry, platforms)
