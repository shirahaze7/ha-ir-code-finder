"""IR Code Finder: test SmartIR codes against a Broadlink remote."""
from __future__ import annotations

import logging
import pathlib

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .http import async_register_views

_LOGGER = logging.getLogger(__name__)
DOMAIN = "ir_code_finder"
DEFAULT_REMOTE_ENTITY = "remote.rm4_pro"
CATEGORIES = ["climate", "fan", "light", "media_player"]
RAW_BASE = "https://raw.githubusercontent.com/smartHomeHub/SmartIR/master/codes"
API_BASE = "https://api.github.com/repos/smartHomeHub/SmartIR/contents/codes"


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    hass.data[DOMAIN] = {
        "entry": entry,
        "remote_entity": entry.data.get("remote_entity", DEFAULT_REMOTE_ENTITY),
        "cache": {},
    }
    async_register_views(hass)
    await _setup_panel(hass)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    # Panel stays registered; re-registering raises. It is harmless when
    # the entry is removed because API views check hass.data.
    hass.data.pop(DOMAIN, None)
    return True


async def _setup_panel(hass: HomeAssistant) -> None:
    from homeassistant.components import frontend
    from homeassistant.components.panel_custom import async_register_panel

    if "ir-code-finder" in hass.data.get(frontend.DATA_PANELS, {}):
        return
    www_dir = pathlib.Path(__file__).parent / "www"
    static_url = "/ir_code_finder_static"
    from homeassistant.components.http import StaticPathConfig

    await hass.http.async_register_static_paths(
        [StaticPathConfig(static_url, str(www_dir), True)]
    )
    await async_register_panel(
        hass,
        webcomponent_name="ir-code-finder-panel",
        frontend_url_path="ir-code-finder",
        sidebar_title="IR Code Finder",
        sidebar_icon="mdi:remote",
        js_url=f"{static_url}/panel.js",
        require_admin=True,
    )
    _LOGGER.info("IR Code Finder panel registered at /ir-code-finder")
