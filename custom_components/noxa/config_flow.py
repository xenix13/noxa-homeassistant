"""Setup from the interface: server address and API key."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_API_KEY, CONF_URL, CONF_VERIFY_SSL
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import NoxaAuthError, NoxaClient, NoxaError, NoxaNotNoxa
from .const import DOMAIN

SCHEMA = vol.Schema({
    vol.Required(CONF_URL): str,
    vol.Required(CONF_API_KEY): str,
    vol.Optional(CONF_VERIFY_SSL, default=True): bool,
})


EXAMPLE_URL = "http://192.168.1.20:8420"


def _normalize(url: str) -> str:
    url = url.strip().rstrip("/")
    return url if "://" in url else "http://" + url


class NoxaConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def _check(self, url: str, key: str, verify: bool) -> tuple[dict, dict, dict[str, str]]:
        client = NoxaClient(async_get_clientsession(self.hass, verify_ssl=verify), url, key.strip(), verify)
        try:
            info = await client.info()
            me = await client.me()
        except NoxaAuthError:
            return {}, {}, {CONF_API_KEY: "invalid_auth"}
        except NoxaNotNoxa:
            return {}, {}, {CONF_URL: "not_noxa"}
        except NoxaError:
            return {}, {}, {"base": "cannot_connect"}
        return info, me, {}

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            url = _normalize(user_input[CONF_URL])
            verify = user_input.get(CONF_VERIFY_SSL, True)
            info, me, errors = await self._check(url, user_input[CONF_API_KEY], verify)
            if not errors:
                await self.async_set_unique_id(url.lower())
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=f"Noxa ({me.get('display_name') or me.get('username')})",
                    data={CONF_URL: url, CONF_API_KEY: user_input[CONF_API_KEY].strip(), CONF_VERIFY_SSL: verify})
        return self.async_show_form(step_id="user", data_schema=self.add_suggested_values_to_schema(SCHEMA, user_input),
                                    errors=errors, description_placeholders={"example": EXAMPLE_URL})

    async def async_step_reauth(self, entry_data: Mapping[str, Any]) -> ConfigFlowResult:
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        entry = self._get_reauth_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            _, _, errors = await self._check(entry.data[CONF_URL], user_input[CONF_API_KEY],
                                             entry.data.get(CONF_VERIFY_SSL, True))
            if not errors:
                return self.async_update_reload_and_abort(
                    entry, data_updates={CONF_API_KEY: user_input[CONF_API_KEY].strip()})
        return self.async_show_form(step_id="reauth_confirm", data_schema=vol.Schema({vol.Required(CONF_API_KEY): str}),
                                    errors=errors, description_placeholders={"url": entry.data[CONF_URL]})
