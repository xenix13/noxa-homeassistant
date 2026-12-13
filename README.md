# Noxa for Home Assistant

Shows your [Noxa](https://github.com/xenix13/Noxa) media server in Home Assistant: library counts, playback in progress
and the latest additions, ready for dashboards and automations.

Requires **Noxa 5.0** or newer (it uses Noxa's stable [public API v1](https://github.com/xenix13/Noxa/blob/main/docs/api.md)).

## Install

**With [HACS](https://hacs.xyz):** *HACS → ⋮ → Custom repositories*, add `https://github.com/xenix13/noxa-homeassistant`
as an *Integration*, then install **Noxa** and restart Home Assistant.

**By hand:** copy `custom_components/noxa` into the `custom_components` folder of your Home Assistant configuration and
restart.

## Set up

1. In Noxa: **Settings → Connected devices → API keys → New key**, name it *Home Assistant* and copy it.
   Use an **administrator's** key to also see playback in progress.
2. In Home Assistant: **Settings → Devices & services → Add integration → Noxa**.
3. Enter the server address (for example `http://192.168.1.20:8420`) and the key.

If the key is deleted in Noxa later, Home Assistant asks for a new one.

## Sensors

| Sensor | State | Attributes |
|---|---|---|
| Movies, Shows, Episodes | Number of titles the key's profile can see | |
| Playing (administrator key only) | Number of playbacks in progress | `sessions`: who, what, playing or paused, direct play or conversion |
| Latest addition | Title of the latest addition | `items`: the 10 latest additions |

The server is checked every 30 seconds.

## Automation example

Turn the living-room lights down when someone starts watching:

```yaml
automation:
  - alias: Dim the lights when Noxa plays
    triggers:
      - trigger: numeric_state
        entity_id: sensor.noxa_playing
        above: 0
    actions:
      - action: light.turn_on
        target:
          entity_id: light.living_room
        data:
          brightness_pct: 20
```

## Development

```
pip install -r requirements_test.txt
pytest
```

The tests run the integration in a real Home Assistant against a fake Noxa server.
