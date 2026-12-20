"""The owner's own top-view photo of the car, shown by the dashboard card.

Uploaded in the integration's options, kept in <config>/lynkco_01_nls/ and served
only to signed-in users (the card asks Home Assistant for a signed link).
"""

from __future__ import annotations

import logging
import shutil
from http import HTTPStatus
from pathlib import Path

from aiohttp import web

from homeassistant.components.file_upload import process_uploaded_file
from homeassistant.components.http import HomeAssistantView
from homeassistant.core import HomeAssistant
from homeassistant.helpers.http import KEY_HASS

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

MAX_BYTES = 10 * 1024 * 1024
ACCEPT = "image/png,image/webp,image/jpeg"
_TYPES = {".png": "image/png", ".webp": "image/webp", ".jpg": "image/jpeg"}
_DATA_VERSIONS = "_image_versions"


class InvalidImage(Exception):
    """The uploaded file is not a PNG, WebP or JPEG image, or is too large."""


def _image_dir(hass: HomeAssistant) -> Path:
    return Path(hass.config.path(DOMAIN))


def _find(hass: HomeAssistant, entry_id: str) -> Path | None:
    for ext in _TYPES:
        path = _image_dir(hass) / f"car_{entry_id}{ext}"
        if path.is_file():
            return path
    return None


def _sniff(head: bytes) -> str | None:
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return ".webp"
    if head[:3] == b"\xff\xd8\xff":
        return ".jpg"
    return None


def _store(hass: HomeAssistant, entry_id: str, file_id: str) -> int:
    with process_uploaded_file(hass, file_id) as src:
        if src.stat().st_size > MAX_BYTES:
            raise InvalidImage("larger than 10 MB")
        with open(src, "rb") as f:
            ext = _sniff(f.read(16))
        if ext is None:
            raise InvalidImage("not a PNG, WebP or JPEG image")
        folder = _image_dir(hass)
        folder.mkdir(exist_ok=True)
        _remove(hass, entry_id)
        dest = folder / f"car_{entry_id}{ext}"
        shutil.copyfile(src, dest)
    return int(dest.stat().st_mtime)


def _remove(hass: HomeAssistant, entry_id: str) -> None:
    while (path := _find(hass, entry_id)) is not None:
        path.unlink()


def _version(hass: HomeAssistant, entry_id: str) -> int | None:
    path = _find(hass, entry_id)
    return int(path.stat().st_mtime) if path else None


def _versions(hass: HomeAssistant) -> dict[str, int | None]:
    return hass.data.setdefault(DOMAIN, {}).setdefault(_DATA_VERSIONS, {})


async def async_store_image(hass: HomeAssistant, entry_id: str, file_id: str) -> None:
    """Keep an uploaded image as this car's photo (raises InvalidImage)."""
    _versions(hass)[entry_id] = await hass.async_add_executor_job(_store, hass, entry_id, file_id)


async def async_remove_image(hass: HomeAssistant, entry_id: str) -> None:
    """Delete this car's photo; the card goes back to its built-in drawing."""
    await hass.async_add_executor_job(_remove, hass, entry_id)
    _versions(hass)[entry_id] = None


async def async_load_image_version(hass: HomeAssistant, entry_id: str) -> None:
    """Read at setup whether this car has a photo (kept for the websocket)."""
    _versions(hass)[entry_id] = await hass.async_add_executor_job(_version, hass, entry_id)


def image_version(hass: HomeAssistant, entry_id: str) -> int | None:
    """The photo's version (its file time), or None when there is no photo."""
    return _versions(hass).get(entry_id)


class CarImageView(HomeAssistantView):
    """Serve a car's photo to signed-in users (the card uses a signed link)."""

    url = f"/api/{DOMAIN}/car_image/{{entry_id}}/{{version}}"
    name = f"api:{DOMAIN}:car_image"
    requires_auth = True

    async def get(self, request: web.Request, entry_id: str, version: str) -> web.StreamResponse:
        hass: HomeAssistant = request.app[KEY_HASS]
        if not entry_id.isalnum():
            return web.Response(status=HTTPStatus.NOT_FOUND)
        path = await hass.async_add_executor_job(_find, hass, entry_id)
        if path is None:
            return web.Response(status=HTTPStatus.NOT_FOUND)
        return web.FileResponse(
            path,
            headers={
                "Content-Type": _TYPES[path.suffix],
                "Cache-Control": "private, max-age=31536000, immutable",
            },
        )
