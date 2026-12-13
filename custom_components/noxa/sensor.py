"""Sensors: library counts, playback in progress, latest addition."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import SensorEntity, SensorEntityDescription, SensorStateClass
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import NoxaConfigEntry
from .const import DOMAIN
from .coordinator import NoxaCoordinator, NoxaData


def _session(s: dict) -> dict:
    return {k: s.get(k) for k in ("user", "title", "state", "mode", "quality", "position_ms")}


def _item(i: dict) -> dict:
    title = i.get("title")
    if i.get("type") == "episode" and i.get("show_title"):
        title = f"{i['show_title']} S{i.get('season') or 0:02d}E{i.get('episode') or 0:02d} · {title}"
    return {"id": i.get("id"), "type": i.get("type"), "title": title, "year": i.get("year"), "added_at": i.get("added_at")}


@dataclass(frozen=True, kw_only=True)
class NoxaSensorDescription(SensorEntityDescription):
    value: Callable[[NoxaData], Any]
    attributes: Callable[[NoxaData], dict] | None = None
    admin_only: bool = False


COUNT = {"state_class": SensorStateClass.MEASUREMENT}
SENSORS = (
    NoxaSensorDescription(key="movies", translation_key="movies", icon="mdi:movie-open", **COUNT,
                          value=lambda d: d.stats.get("movies")),
    NoxaSensorDescription(key="shows", translation_key="shows", icon="mdi:television-classic", **COUNT,
                          value=lambda d: d.stats.get("shows")),
    NoxaSensorDescription(key="episodes", translation_key="episodes", icon="mdi:filmstrip-box-multiple", **COUNT,
                          value=lambda d: d.stats.get("episodes")),
    NoxaSensorDescription(key="active_sessions", translation_key="active_sessions", icon="mdi:play-network", **COUNT,
                          admin_only=True, value=lambda d: len(d.sessions or []),
                          attributes=lambda d: {"sessions": [_session(s) for s in d.sessions or []]}),
    NoxaSensorDescription(key="latest", translation_key="latest", icon="mdi:new-box",
                          value=lambda d: _item(d.recent[0])["title"][:255] if d.recent else None,
                          attributes=lambda d: {"items": [_item(i) for i in d.recent]}),
)


async def async_setup_entry(hass: HomeAssistant, entry: NoxaConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    coordinator = entry.runtime_data
    admin = bool(coordinator.me.get("is_admin"))
    async_add_entities(NoxaSensor(coordinator, d) for d in SENSORS if admin or not d.admin_only)


class NoxaSensor(CoordinatorEntity[NoxaCoordinator], SensorEntity):
    _attr_has_entity_name = True
    entity_description: NoxaSensorDescription

    def __init__(self, coordinator: NoxaCoordinator, description: NoxaSensorDescription) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        entry = coordinator.config_entry
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)}, name="Noxa", manufacturer="Noxa",
            sw_version=coordinator.info.get("version"), configuration_url=coordinator.client.url,
            entry_type=DeviceEntryType.SERVICE)

    @property
    def native_value(self) -> Any:
        return self.entity_description.value(self.coordinator.data)

    @property
    def extra_state_attributes(self) -> dict | None:
        a = self.entity_description.attributes
        return a(self.coordinator.data) if a else None
