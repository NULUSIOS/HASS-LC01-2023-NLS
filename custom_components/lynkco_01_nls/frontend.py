"""Serves the Lynk & Co dashboard card and tells it which entities belong to which car."""

from __future__ import annotations

import hashlib
import json
import logging
import re
from pathlib import Path

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er

from .car_image import CarImageView, image_version
from .const import CONFIG_SCAN_INTERVAL_KEY, CONFIG_VIN_KEY, DOMAIN

_LOGGER = logging.getLogger(__name__)

CARD_URL = "/lynkco_01_nls_static/lynkco-01-nls-card.js"
_DATA_FRONTEND = "lynkco_01_nls_frontend_registered"


def entity_key(unique_id: str, vin: str | None) -> str:
    """Turn a unique_id like 'VIN_Lynk & Co Battery' into 'battery'."""
    key = unique_id
    if vin:
        key = key.replace(vin, "")
    key = key.replace("Lynk & Co ", "")
    key = re.sub(r"[^a-z0-9]+", "_", key.lower()).strip("_")
    return key


async def async_setup_frontend(hass: HomeAssistant) -> None:
    """Register the card file, load it on every dashboard, add the websocket command."""
    if hass.data.get(_DATA_FRONTEND):
        return
    hass.data[_DATA_FRONTEND] = True

    www = Path(__file__).parent / "www"
    manifest = await hass.async_add_executor_job(
        lambda: json.loads((Path(__file__).parent / "manifest.json").read_text())
    )
    version = manifest.get("version", "0")
    # Add a fingerprint of the card file, so browsers and the mobile app pick up
    # every change (not only version bumps) after a restart.
    digest = await hass.async_add_executor_job(
        lambda: hashlib.sha1((www / "lynkco-01-nls-card.js").read_bytes()).hexdigest()[:8]
    )

    await hass.http.async_register_static_paths(
        [StaticPathConfig("/lynkco_01_nls_static", str(www), False)]
    )
    add_extra_js_url(hass, f"{CARD_URL}?v={version}-{digest}")
    websocket_api.async_register_command(hass, ws_entities)
    hass.http.register_view(CarImageView())
    hass.data.setdefault(DOMAIN, {})["_version"] = version


@websocket_api.websocket_command({vol.Required("type"): "lynkco_01_nls/entities"})
@callback
def ws_entities(hass: HomeAssistant, connection, msg) -> None:
    """Return, per car, a map of card keys to entity IDs."""
    registry = er.async_get(hass)
    cars = []
    for entry in hass.config_entries.async_entries(DOMAIN):
        vin = entry.data.get(CONFIG_VIN_KEY)
        entities = {}
        for reg in er.async_entries_for_config_entry(registry, entry.entry_id):
            if reg.disabled_by is not None:
                continue
            entities[entity_key(reg.unique_id, vin)] = reg.entity_id
        cars.append(
            {
                "entry_id": entry.entry_id,
                "title": entry.title,
                "vin": vin,
                "scan_minutes": max(60, entry.options.get(CONFIG_SCAN_INTERVAL_KEY, 240)),
                "image_version": image_version(hass, entry.entry_id),
                "entities": entities,
            }
        )
    connection.send_result(
        msg["id"],
        {"version": hass.data.get(DOMAIN, {}).get("_version"), "cars": cars},
    )
