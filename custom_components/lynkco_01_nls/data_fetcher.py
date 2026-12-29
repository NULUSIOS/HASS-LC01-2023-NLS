import aiohttp
import logging

from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .car_cloud_tls import CERTIFICATE_CHANGED, car_cloud_ssl
from .token_manager import get_ccc_token, refresh_tokens, set_auth_failed

_LOGGER = logging.getLogger(__name__)

base_url = "https://vehicle-data-tls.aion.connectedcar.cloud/api/v1/vds/vehicles/"
address_base_url = "https://geospatial-locator-tls.aion.connectedcar.cloud/geospatial-locator/api/geocoding/v1/position?"


async def async_fetch_vehicle_address_data(hass, vin, latitude, longitude):
    url = f"{address_base_url}latitude={latitude}&longitude={longitude}"
    return await async_fetch_vehicle_data(hass, url, vin)


async def async_fetch_vehicle_shadow_data(hass, vin):
    url = f"{base_url}{vin}/data/shadow"
    return await async_fetch_vehicle_data(hass, url, vin)


async def async_fetch_vehicle_record_data(hass, vin):
    url = f"{base_url}{vin}/data/record"
    return await async_fetch_vehicle_data(hass, url, vin)


async def async_fetch_vehicle_data(hass, url, vin, _retry=True):
    """Fetch vehicle data using the CCC token.

    On HTTP 401 the tokens are refreshed once and the call retried; a second
    401 means the login is no longer valid.
    """
    ccc_token = await get_ccc_token(hass)
    if not ccc_token:
        _LOGGER.error("Failed to retrieve CCC token.")
        return None

    headers = {
        "Authorization": f"Bearer {ccc_token}",
        "Content-Type": "application/json",
    }

    try:
        async with async_get_clientsession(hass).get(
            url, headers=headers, ssl=car_cloud_ssl(hass, vin)
        ) as response:
            if response.status == 200:
                set_auth_failed(hass, False)
                return await response.json()
            if response.status == 401:
                if _retry:
                    _LOGGER.warning("Vehicle data returned 401, refreshing tokens")
                    await refresh_tokens(hass)
                    return await async_fetch_vehicle_data(hass, url, vin, _retry=False)
                set_auth_failed(hass, True)
                raise ConfigEntryAuthFailed(
                    "Lynk & Co rejected the login, please log in again."
                )
            _LOGGER.error(
                f"Failed to fetch vehicle data, HTTP status: {response.status}, response: {await response.text()}"
            )
            return None
    except ConfigEntryAuthFailed:
        raise
    except aiohttp.ClientConnectorCertificateError as error:
        _LOGGER.error("%s (%s)", CERTIFICATE_CHANGED, error)
        return None
    except Exception as error:
        _LOGGER.error("Exception occurred while fetching vehicle data: %s", str(error))
        return None
