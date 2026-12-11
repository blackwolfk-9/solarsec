# Architecture

This is the system as it is in the code today, plus what is still only planned. I marked what we have not checked on the real hardware yet.

## The path of the data

```mermaid
flowchart LR
    INV[Hoymiles microinverter] -- radio --> DTU[ESP32 with OpenDTU]
    DTU -- MQTT publish --> BROKER[MQTT broker]
    BROKER -- MQTT subscribe --> DRIVER[drivers/hoymiles_mqtt.py]
    DRIVER -- Sample --> APP[app.py]
    APP -- WebSocket, JSON --> PAGE[index.html in kiosk browser]
```

Everything from the broker to the page runs on the Raspberry Pi. Nothing in this path leaves the local network.

For comparison, the normal path of a Hoymiles system is: inverter → radio → Hoymiles DTU → internet → Hoymiles cloud → app. We replace the DTU with OpenDTU and everything after it with our own display.

## Components

| Component | Where it runs | Job |
|---|---|---|
| OpenDTU | ESP32 next to the inverter | Talks to the inverter over radio, publishes values over MQTT |
| MQTT broker | Pi (planned: Mosquitto) | Passes messages from OpenDTU to whoever subscribed |
| `display/drivers/hoymiles_mqtt.py` | Pi | Knows the OpenDTU topics, checks the values, builds a `Sample` |
| `display/model.py` | Pi | Defines `Sample`, the only thing the rest of the app knows about a solar system |
| `display/app.py` | Pi | Reads a sample once per second and hands it to the web part |
| `display/web.py` + `index.html` | Pi, kiosk browser | Serves the page and pushes samples over a WebSocket |

## The three interfaces

**1. OpenDTU → driver: MQTT.** Publish/subscribe. OpenDTU does not know we exist, it only publishes to the broker. That is why Daniel's fake sender (#13) can replace it without changing our code.

**2. Driver → app: `Sample`.** Five fields: `ts`, `pv_power_w`, `yield_day_wh`, `online`, `asleep`. No Hoymiles words in it. At night `pv_power_w` is `None` and not `0`, because "no value" and "zero watts" are different things for the person reading the display.

**3. App → page: WebSocket.** The server pushes one JSON message per second. The page never sends anything back. Since #15 the message also has `demo`, which is true in expo mode so the page can say that the values are made up. It is not a field of `Sample` on purpose: `Sample` says what the solar system is doing, `demo` says where the values come from.

## Decisions, and what I think of them

**MQTT instead of asking OpenDTU over HTTP.** OpenDTU also has a REST API we could poll. With MQTT we get new values when they exist and the sender stays independent of us. The price is one more part that can fail, the broker. I think it is the right choice for us, mostly because it made the fake sender for the expo so easy.

**Vendor knowledge only in `drivers/`.** This is the rule that should make a second vendor possible. It was in `CLAUDE.md` from the start and it still got broken: `app.py` imported `HoymilesMqtt` directly and knew all the MQTT settings, and nobody noticed because nothing checked it. Since #16 the driver is built in `display/drivers/__init__.py` (`load`), and `tests/test_vendor_rule.py` fails when a vendor word shows up in `app.py`, `web.py`, `model.py` or `index.html`. That test already did its job once: after #15 and #16 were merged in the wrong order, `app.py` was broken on main and this test was the one that failed (fixed in #17). What is still open: we have exactly one driver, so the `Sample` interface has never been tested against a second system. See `specs/sigenergy-driver.md`.

**Web server only on `127.0.0.1`.** The page can only be opened on the Pi itself. There is no login on the page, so this is what protects it. If we ever want to see the values on a phone, we need authentication first, not just a different bind address.

**Values from MQTT are not trusted.** `to_number` drops everything that is not a finite number in a sane range. Anyone on the same broker can publish to our topic, so this check is needed, but it does not tell us who sent the message.

## What is weak or not checked

- MQTT runs on port 1883 without TLS. Username and password would travel in clear text through the network. On a home network I can live with that, on the university network I would not. OpenDTU supports MQTT with TLS, we have not set it up.
- The topics in the driver come from the OpenDTU documentation. We have not recorded real messages from the inverter at CODE yet (see `docs/pi-setup.md`, step 6).
- "Local" means the owner now runs the ESP32, the Pi and the broker. Nobody updates them for us. With the vendor cloud that work was the vendor's.
- We only read. We never send anything to the inverter.
