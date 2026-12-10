import asyncio
import logging
import math
import os

from display import app
from display.drivers import fake_opendtu

# Expo mode: start the fake OpenDTU sender and the normal display together.
# Needs a local MQTT broker (Mosquitto). Start with: python -m display.expo

# Own topic, so fake values never mix with the real OpenDTU.
FAKE_TOPIC = "fake"


def parse_speed(text):
    # FAKE_SPEED is optional. 1 = real time, 60 = one day in 24 minutes,
    # 3600 = one day in 24 seconds (the maximum).
    if text is None:
        return 1.0
    try:
        speed = float(text)
    except ValueError:
        speed = 0.0
    # Above 3600 one step would skip hours, and the day would not add up.
    if not math.isfinite(speed) or not (0 < speed <= 3600):
        raise SystemExit(
            f"FAKE_SPEED must be a number > 0 and at most 3600, got: {text}")
    return speed


def configure(env):
    # Settings for the display and the sender. Returns the speed.
    speed = parse_speed(env.get("FAKE_SPEED"))
    env.setdefault("MQTT_HOST", "localhost")
    env["MQTT_BASE_TOPIC"] = FAKE_TOPIC
    return speed


async def main():
    speed = configure(os.environ)
    sender = asyncio.create_task(fake_opendtu.run(
        host=os.environ["MQTT_HOST"],
        port=int(os.environ.get("MQTT_PORT", "1883")),
        base_topic=os.environ["MQTT_BASE_TOPIC"],
        user=os.environ.get("MQTT_USER"),
        password=os.environ.get("MQTT_PASSWORD"),
        speed=speed,
    ))
    try:
        # The normal display, reading the fake topic like a real one.
        # demo=True: the page shows a "Demo data" note next to the values.
        await app.main(demo=True)
    finally:
        sender.cancel()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())
