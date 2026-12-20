"""Move a car from the old `lynkco` domain to `lynkco_01_nls`.

Up to version 2.0.1 this integration used the domain `lynkco`, the same domain as
other Lynk & Co integrations. From 3.0.0 it has its own domain. A car that was set
up under `lynkco` (with this integration or the one it was forked from) can be
imported from the "Add integration" dialog:

1. The config flow copies the saved Lynk & Co login (no new login needed) and
   creates the new entry with the old entry's name and options, remembering the
   old entry's id in CONF_MIGRATE_FROM.
2. When the new entry is set up, before any entity is created, the old entry is
   unloaded and its device and entities are moved to the new entry. Entity IDs,
   names, icons, areas, labels and history stay as they were.
3. The old entry is removed.
"""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.const import STATE_UNKNOWN
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.helpers.storage import Store

from .const import CONFIG_VIN_KEY, DOMAIN, STORAGE_VERSION
from .token_manager import get_token_storage

_LOGGER = logging.getLogger(__name__)

LEGACY_DOMAIN = "lynkco"
LEGACY_TOKEN_STORE = "lynkco_tokens"
CONF_MIGRATE_FROM = "migrate_from_entry"


@callback
def legacy_entries(hass: HomeAssistant) -> list[ConfigEntry]:
    """Old `lynkco` entries for a car that is not set up under the new domain yet."""
    vins = {e.data.get(CONFIG_VIN_KEY) for e in hass.config_entries.async_entries(DOMAIN)}
    return [
        entry
        for entry in hass.config_entries.async_entries(LEGACY_DOMAIN)
        if entry.data.get(CONFIG_VIN_KEY) and entry.data.get(CONFIG_VIN_KEY) not in vins
    ]


async def async_copy_legacy_tokens(hass: HomeAssistant) -> bool:
    """Copy the saved login from the old domain's storage. True if one was found."""
    old_tokens = await Store(hass, STORAGE_VERSION, LEGACY_TOKEN_STORE).async_load()
    if not old_tokens:
        return False
    store = get_token_storage(hass)
    tokens = await store.async_load() or {}
    tokens.update(old_tokens)
    await store.async_save(tokens)
    return True


async def async_finish_legacy_import(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Move the old entry's device and entities to `entry`, then remove the old entry."""
    old_id = entry.data.get(CONF_MIGRATE_FROM)
    if not old_id:
        return

    old = hass.config_entries.async_get_entry(old_id)
    if old is not None:
        if old.state is ConfigEntryState.LOADED:
            await hass.config_entries.async_unload(old_id)

        ent_reg = er.async_get(hass)
        moved = 0
        for reg in er.async_entries_for_config_entry(ent_reg, old_id):
            # An unloaded entity keeps an "unavailable (restored)" state, which the
            # registry refuses to migrate; the new entity writes its real state.
            state = hass.states.get(reg.entity_id)
            if state is not None and state.state != STATE_UNKNOWN:
                hass.states.async_remove(reg.entity_id)
            ent_reg.async_update_entity_platform(
                reg.entity_id, DOMAIN, new_config_entry_id=entry.entry_id
            )
            moved += 1

        # Devices after entities: taking the old entry off a device deletes the
        # old entry's entities on it, so they must have moved already.
        dev_reg = dr.async_get(hass)
        for device in dr.async_entries_for_config_entry(dev_reg, old_id):
            identifiers = {
                (DOMAIN, ident) if dom == LEGACY_DOMAIN else (dom, ident)
                for dom, ident in device.identifiers
            }
            dev_reg.async_update_device(
                device.id,
                add_config_entry_id=entry.entry_id,
                new_identifiers=identifiers,
            )
            dev_reg.async_update_device(device.id, remove_config_entry_id=old_id)

        await hass.config_entries.async_remove(old_id)
        _LOGGER.info(
            "Imported car %s from the old '%s' entry: moved %s entities, removed the old entry",
            entry.title,
            LEGACY_DOMAIN,
            moved,
        )

    hass.config_entries.async_update_entry(
        entry, data={k: v for k, v in entry.data.items() if k != CONF_MIGRATE_FROM}
    )
