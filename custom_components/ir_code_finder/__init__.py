"""IR Code Finder: test SmartIR codes against a Broadlink remote."""
from __future__ import annotations

import logging
import pathlib

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import DOMAIN
from .http import async_register_views

_LOGGER = logging.getLogger(__name__)
from .const import DEFAULT_REMOTE_ENTITY


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    hass.data[DOMAIN] = {
        "entry": entry,
        "remote_entity": entry.data.get("remote_entity", DEFAULT_REMOTE_ENTITY),
        "cache": {},
    }
    async_register_views(hass)
    await _setup_panel(hass)
    await hass.config_entries.async_forward_entry_setups(entry, ["light"])
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    return True


async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    # Panel stays registered; re-registering raises. It is harmless when
    # the entry is removed because API views check hass.data.
    await hass.config_entries.async_unload_platforms(entry, ["light"])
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
        js_url=f"{static_url}/panel.js?v=1.1.1",
        require_admin=True,
    )
    _LOGGER.info("IR Code Finder panel registered at /ir-code-finder")
