"""Light platform: entities registered from found IR codes."""
from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.light import LightEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .http import async_get_code_file

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    registered = entry.options.get("registered", [])
    entities = [
        RegisteredLight(hass, entry, item)
        for item in registered
        if item.get("category") == "light"
    ]
    async_add_entities(entities)


class RegisteredLight(LightEntity):
    """A ceiling light controlled by a SmartIR code found via the panel."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, item: dict) -> None:
        self._hass = hass
        self._entry = entry
        self._category = item["category"]
        self._code = str(item["code"])
        self._attr_name = item.get("name") or f"IR Light {self._code}"
        self._attr_unique_id = f"{DOMAIN}_{self._category}_{self._code}"
        self._attr_is_on = False

    async def _send(self, *command_names: str) -> bool:
        cfg = self._hass.data.get(DOMAIN)
        if not cfg:
            return False
        data = await async_get_code_file(self._hass, self._category, self._code)
        if not data:
            return False
        commands = data["_commands"]
        for name in command_names:
            if name in commands:
                await self._hass.services.async_call(
                    "remote",
                    "send_command",
                    {
                        "entity_id": cfg["remote_entity"],
                        "command": f"b64:{commands[name]}",
                    },
                    blocking=True,
                )
                return True
        _LOGGER.warning("No command %s in %s/%s", command_names, self._category, self._code)
        return False

    async def async_turn_on(self, **kwargs: Any) -> None:
        if await self._send("on", "power", "toggle"):
            self._attr_is_on = True
            self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        if await self._send("off", "power", "toggle"):
            self._attr_is_on = False
            self.async_write_ha_state()
