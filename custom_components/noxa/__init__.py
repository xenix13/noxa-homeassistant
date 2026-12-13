"""Noxa, the self-hosted media server, in Home Assistant."""
from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_API_KEY, CONF_URL, CONF_VERIFY_SSL, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, ConfigEntryNotReady
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import NoxaAuthError, NoxaClient, NoxaError
from .coordinator import NoxaCoordinator

PLATFORMS = [Platform.SENSOR]

type NoxaConfigEntry = ConfigEntry[NoxaCoordinator]


async def async_setup_entry(hass: HomeAssistant, entry: NoxaConfigEntry) -> bool:
    verify = entry.data.get(CONF_VERIFY_SSL, True)
    client = NoxaClient(async_get_clientsession(hass, verify_ssl=verify), entry.data[CONF_URL],
                        entry.data[CONF_API_KEY], verify)
    try:
        info = await client.info()
        me = await client.me()
    except NoxaAuthError as e:
        raise ConfigEntryAuthFailed(str(e)) from e
    except NoxaError as e:
        raise ConfigEntryNotReady(str(e)) from e
    coordinator = NoxaCoordinator(hass, entry, client, info, me)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: NoxaConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
