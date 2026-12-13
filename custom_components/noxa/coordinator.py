"""Polls the Noxa server and shares the answers with the sensors."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import timedelta
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import NoxaAuthError, NoxaClient, NoxaError
from .const import DEFAULT_SCAN_INTERVAL, DOMAIN

_LOGGER = logging.getLogger(__name__)


@dataclass
class NoxaData:
    stats: dict
    recent: list
    sessions: list | None = field(default=None)  # None: the key's profile is not an administrator


class NoxaCoordinator(DataUpdateCoordinator[NoxaData]):
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, client: NoxaClient, info: dict, me: dict) -> None:
        super().__init__(hass, _LOGGER, name=DOMAIN, config_entry=entry,
                         update_interval=timedelta(seconds=DEFAULT_SCAN_INTERVAL))
        self.client = client
        self.info = info
        self.me = me

    async def _async_update_data(self) -> NoxaData:
        try:
            stats = await self.client.stats()
            recent = await self.client.recent(10)
            sessions = await self.client.sessions() if self.me.get("is_admin") else None
        except NoxaAuthError as e:
            raise ConfigEntryAuthFailed(str(e)) from e
        except NoxaError as e:
            raise UpdateFailed(str(e)) from e
        return NoxaData(stats=stats, recent=recent, sessions=sessions)
