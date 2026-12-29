import logging

from .const import (
    CONFIG_VIN_KEY,
    COORDINATOR,
    DATA_IS_FORCE_UPDATE,
    DOMAIN,
)
import aiohttp
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .car_cloud_tls import CERTIFICATE_CHANGED, car_cloud_ssl
from .token_manager import get_ccc_token, get_user_id

_LOGGER = logging.getLogger(__name__)

# usageMode values that mean someone is using/driving the car.
DRIVING_USAGE_MODES = ("DRIVING",)


def _get(data, path):
    for key in path.split("."):
        if not isinstance(data, dict):
            return None
        data = data.get(key)
    return data


def _entry_data_for_vin(hass, vin):
    for value in hass.data.get(DOMAIN, {}).values():
        if isinstance(value, dict) and COORDINATOR in value:
            if value.get(CONFIG_VIN_KEY) == vin:
                return value
    return None


def driving_reason(data):
    """Return why the car looks like it is being driven, or None."""
    speed = _get(data, "vehicle_record.speed.speed")
    try:
        if speed is not None and float(speed) > 0:
            return f"speed {speed} km/h"
    except (TypeError, ValueError):
        pass
    usage = _get(data, "vehicle_shadow.bvs.usageMode")
    if usage in DRIVING_USAGE_MODES:
        return f"usage mode {usage}"
    return None


async def ensure_not_driving(hass, vin, command):
    """Refresh the car's data and refuse remote commands while it is driving."""
    entry_data = _entry_data_for_vin(hass, vin)
    if entry_data is None:
        return
    coordinator = entry_data[COORDINATOR]
    entry_data[DATA_IS_FORCE_UPDATE] = True  # fetch even during dark hours
    await coordinator.async_refresh()
    data = coordinator.data or {}
    _LOGGER.debug(
        "Pre-command check for %s: usageMode=%s engine=%s speed=%s",
        command,
        _get(data, "vehicle_shadow.bvs.usageMode"),
        _get(data, "vehicle_shadow.bvs.engineStatus"),
        _get(data, "vehicle_record.speed.speed"),
    )
    reason = driving_reason(data)
    if reason:
        _LOGGER.warning("Refused %s: the car appears to be driving (%s)", command, reason)
        raise HomeAssistantError(
            f"Not sent: the car appears to be driving ({reason})."
        )


async def make_http_request(hass, url, data, vin):
    command = url.rsplit("/", 1)[-1]
    # Stopping pre-climate is always allowed; everything else waits for a parked car.
    if not (command == "climate" and data.get("command") == "STOP"):
        await ensure_not_driving(hass, vin, f"{command} {data.get('command', '')}".strip())
    ccc_token = await get_ccc_token(hass)
    user_id = await get_user_id(hass, ccc_token, vin)
    headers = {
        "user-agent": "LynkCo/3016 CFNetwork/1492.0.1 Darwin/23.3.0",
        "accept": "application/json",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "keep-alive",
        "userId": user_id,
        "X-B3-TraceId": "2d3c260f81d6c8e9548d1ddd3db2d482",
        "Authorization": f"Bearer {ccc_token}",
    }
    try:
        async with async_get_clientsession(hass).post(
            url, headers=headers, json=data, ssl=car_cloud_ssl(hass, vin)
        ) as response:
            if response.status == 200:
                return True
            else:
                _LOGGER.error(
                    f"Failed to execute command, HTTP status: {response.status}, response: {await response.text()}"
                )
                return False
    except aiohttp.ClientConnectorCertificateError as error:
        raise HomeAssistantError(CERTIFICATE_CHANGED) from error


async def start_climate(hass, vin, climate_level, duration_in_minutes):
    data = {
        "climateLevel": climate_level,
        "command": "START",
        "dayofweek": ["ONCE"],
        "durationInSeconds": duration_in_minutes * 60,
        "scheduledTime": 10,
        "heatItems": ["ALL"],
        "startTimeOfDay": "00:00",
        "timerId": "1",
        "ventilationItems": ["ALL"],
    }
    if await make_http_request(
        hass,
        f"https://remote-vehicle-control-tls.aion.connectedcar.cloud/api/v1/rvc/vehicles/{vin}/remotecontrol/climate",
        data,
        vin,
    ):
        _LOGGER.info("Successfully sent start climate to Lynk backend")


async def stop_climate(hass, vin):
    data = {
        "command": "STOP",
        "dayofweek": ["ONCE"],
        "startTimeOfDay": "00:00",
        "durationInSeconds": 1,
        "timerId": "1",
        "ventilationItems": ["ALL"],
        "scheduledTime": 10,
    }
    if await make_http_request(
        hass,
        f"https://remote-vehicle-control-tls.aion.connectedcar.cloud/api/v1/rvc/vehicles/{vin}/remotecontrol/climate",
        data,
        vin,
    ):
        _LOGGER.info("Successfully sent stop climate to Lynk backend")


async def start_engine(hass, vin, duration_in_minutes):
    data = {
        "command": "START",
        "durationInSeconds": duration_in_minutes * 60,
    }
    if await make_http_request(
        hass,
        f"https://remote-vehicle-control-tls.aion.connectedcar.cloud/api/v1/rvc/vehicles/{vin}/remotecontrol/engine",
        data,
        vin,
    ):
        _LOGGER.info("Successfully sent start engine to Lynk backend")


async def stop_engine(hass, vin):
    data = {
        "command": "STOP",
        "durationInSeconds": 1800,
    }
    if await make_http_request(
        hass,
        f"https://remote-vehicle-control-tls.aion.connectedcar.cloud/api/v1/rvc/vehicles/{vin}/remotecontrol/engine",
        data,
        vin,
    ):
        _LOGGER.info("Successfully sent stop engine to Lynk backend")


async def lock_doors(hass, vin):
    data = {
        "doorItems": ["ALL_DOORS"],
        "targetItems": [
            "TRUNK",
            "HOOD",
            "TANK_FLAG",
            "BACK_CHARGE_LID",
            "FRONT_CHARGE_LID",
        ],
    }
    if await make_http_request(
        hass,
        f"https://remote-vehicle-control-tls.aion.connectedcar.cloud/api/v1/rvc/vehicles/{vin}/remotecontrol/doorlock",
        data,
        vin,
    ):
        _LOGGER.info("Successfully sent lock doors to Lynk backend")


async def unlock_doors(hass, vin):
    data = {
        "doorItems": ["ALL_DOORS"],
        "targetItems": [
            "TRUNK",
            "FRONT_CHARGE_LID",
        ],
        "durationInSeconds": 15,
        "timeStart": 0,
    }
    if await make_http_request(
        hass,
        f"https://remote-vehicle-control-tls.aion.connectedcar.cloud/api/v1/rvc/vehicles/{vin}/remotecontrol/doorunlock",
        data,
        vin,
    ):
        _LOGGER.info("Successfully sent unlock doors to Lynk backend")


async def start_flash_lights(hass, vin):
    data = {
        "command": "START",
        "control": "FLASH",
    }
    if await make_http_request(
        hass,
        f"https://remote-vehicle-control-tls.aion.connectedcar.cloud/api/v1/rvc/vehicles/{vin}/remotecontrol/honkflash",
        data,
        vin,
    ):
        _LOGGER.info("Successfully sent start flash to Lynk backend")


async def start_honk(hass, vin):
    data = {
        "command": "START",
        "control": "HONK",
    }
    if await make_http_request(
        hass,
        f"https://remote-vehicle-control-tls.aion.connectedcar.cloud/api/v1/rvc/vehicles/{vin}/remotecontrol/honkflash",
        data,
        vin,
    ):
        _LOGGER.info("Successfully sent start honk to Lynk backend")


async def start_honk_flash(hass, vin):
    data = {
        "command": "START",
        "control": "HONK_FLASH",
    }
    if await make_http_request(
        hass,
        f"https://remote-vehicle-control-tls.aion.connectedcar.cloud/api/v1/rvc/vehicles/{vin}/remotecontrol/honkflash",
        data,
        vin,
    ):
        _LOGGER.info("Successfully sent start honk and flash to Lynk backend")


async def stop_flash_lights(hass, vin):
    data = {
        "command": "STOP",
        "control": "FLASH",
    }
    if await make_http_request(
        hass,
        f"https://remote-vehicle-control-tls.aion.connectedcar.cloud/api/v1/rvc/vehicles/{vin}/remotecontrol/honkflash",
        data,
        vin,
    ):
        _LOGGER.info("Successfully sent stop flash to Lynk backend")


async def stop_honk(hass, vin):
    data = {
        "command": "STOP",
        "control": "HONK",
    }
    if await make_http_request(
        hass,
        f"https://remote-vehicle-control-tls.aion.connectedcar.cloud/api/v1/rvc/vehicles/{vin}/remotecontrol/honkflash",
        data,
        vin,
    ):
        _LOGGER.info("Successfully sent stop honk to Lynk backend")


async def force_update_data(hass, entry):
    """Trigger a force data update, bypassing the nightly time check."""
    hass.data[DOMAIN][entry.entry_id][DATA_IS_FORCE_UPDATE] = True
    coordinator = hass.data[DOMAIN][entry.entry_id][COORDINATOR]
    await coordinator.async_request_refresh()
