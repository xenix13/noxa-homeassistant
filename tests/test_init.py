"""Config flow and sensors against a fake Noxa server (the answers of the public API v1)."""
from homeassistant import config_entries
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_API_KEY, CONF_URL, CONF_VERIFY_SSL
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.noxa.const import DOMAIN

URL = "http://noxa.test:8420"
KEY = "nxk_" + "a" * 43
INFO = {"name": "Noxa", "version": "5.0.0", "api_version": "1", "setup_done": True}
ME = {"id": "1", "username": "alex", "display_name": "Alex", "is_admin": True}
STATS = {"movies": 34, "shows": 12, "episodes": 2186, "libraries": 3, "active_sessions": 1}
SESSIONS = [{"id": "s1", "user": "Léa", "title": "Brume", "state": "playing", "position_ms": 60000, "mode": "direct",
             "quality": "original", "started_at": 1}]
RECENT = [{"id": "9", "type": "episode", "title": "Le départ", "show_title": "Mera x Death", "season": 1, "episode": 2,
           "year": 2027, "added_at": 10}, {"id": "8", "type": "movie", "title": "Brume", "year": 2024, "added_at": 5}]


def serve(aioclient_mock, me=ME, key=KEY):
    aioclient_mock.get(f"{URL}/api/v1/info", json=INFO)
    for path, body in (("me", me), ("stats", STATS), ("sessions", SESSIONS), ("recent?limit=10", RECENT)):
        aioclient_mock.get(f"{URL}/api/v1/{path}", json=body)


async def test_flow_creates_entry(hass, aioclient_mock):
    serve(aioclient_mock)
    r = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert r["type"] is FlowResultType.FORM
    r = await hass.config_entries.flow.async_configure(r["flow_id"], {CONF_URL: "noxa.test:8420/", CONF_API_KEY: KEY})
    assert r["type"] is FlowResultType.CREATE_ENTRY
    assert r["title"] == "Noxa (Alex)"
    assert r["data"] == {CONF_URL: URL, CONF_API_KEY: KEY, CONF_VERIFY_SSL: True}


async def test_flow_errors(hass, aioclient_mock):
    aioclient_mock.get(f"{URL}/api/v1/info", json=INFO)
    aioclient_mock.get(f"{URL}/api/v1/me", status=401)
    r = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    r = await hass.config_entries.flow.async_configure(r["flow_id"], {CONF_URL: URL, CONF_API_KEY: "nxk_bad"})
    assert r["errors"] == {CONF_API_KEY: "invalid_auth"}
    aioclient_mock.clear_requests()
    aioclient_mock.get(f"{URL}/api/v1/info", status=404)
    r = await hass.config_entries.flow.async_configure(r["flow_id"], {CONF_URL: URL, CONF_API_KEY: KEY})
    assert r["errors"] == {CONF_URL: "not_noxa"}


async def test_sensors(hass, aioclient_mock):
    serve(aioclient_mock)
    entry = MockConfigEntry(domain=DOMAIN, data={CONF_URL: URL, CONF_API_KEY: KEY, CONF_VERIFY_SSL: True}, unique_id=URL)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED
    assert hass.states.get("sensor.noxa_movies").state == "34"
    assert hass.states.get("sensor.noxa_episodes").state == "2186"
    playing = hass.states.get("sensor.noxa_playing")
    assert playing.state == "1"
    assert playing.attributes["sessions"][0]["title"] == "Brume"
    latest = hass.states.get("sensor.noxa_latest_addition")
    assert latest.state == "Mera x Death S01E02 · Le départ"
    assert len(latest.attributes["items"]) == 2


async def test_no_sessions_sensor_without_admin_key(hass, aioclient_mock):
    serve(aioclient_mock, me={**ME, "is_admin": False})
    entry = MockConfigEntry(domain=DOMAIN, data={CONF_URL: URL, CONF_API_KEY: KEY, CONF_VERIFY_SSL: True}, unique_id=URL)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get("sensor.noxa_playing") is None
    assert hass.states.get("sensor.noxa_movies").state == "34"


async def test_deleted_key_asks_for_a_new_one(hass, aioclient_mock):
    aioclient_mock.get(f"{URL}/api/v1/info", json=INFO)
    aioclient_mock.get(f"{URL}/api/v1/me", status=401)
    entry = MockConfigEntry(domain=DOMAIN, data={CONF_URL: URL, CONF_API_KEY: KEY, CONF_VERIFY_SSL: True}, unique_id=URL)
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.SETUP_ERROR
    flows = hass.config_entries.flow.async_progress()
    assert [f["context"]["source"] for f in flows] == ["reauth"]
