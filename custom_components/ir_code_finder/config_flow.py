"""Config flow for IR Code Finder."""
from __future__ import annotations

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers import selector

from .const import DEFAULT_REMOTE_ENTITY, DOMAIN


class IRCodeFinderConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        if user_input is not None:
            await self.async_set_unique_id(DOMAIN)
            self._abort_if_unique_id_configured()
            return self.async_create_entry(title="IR Code Finder", data=user_input)
        remotes = [
            state.entity_id
            for state in self.hass.states.async_all("remote")
        ]
        if len(remotes) == 1:
            await self.async_set_unique_id(DOMAIN)
            self._abort_if_unique_id_configured()
            return self.async_create_entry(
                title="IR Code Finder", data={"remote_entity": remotes[0]}
            )
        default = DEFAULT_REMOTE_ENTITY if DEFAULT_REMOTE_ENTITY in remotes else (
            remotes[0] if remotes else DEFAULT_REMOTE_ENTITY
        )
        schema = vol.Schema(
            {
                vol.Required("remote_entity", default=default): selector.EntitySelector(
                    selector.EntitySelectorConfig(domain="remote")
                )
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema)
