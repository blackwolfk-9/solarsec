import asyncio
import logging
import math
import time

import aiomqtt

from display.model import Sample

log = logging.getLogger(__name__)


def to_number(text, low, high):
    try:
        value = float(text)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(value):
        return None
    if not (low <= value <= high):
        return None
    return value


class HoymilesMqtt:
    def __init__(self, host, port, base_topic, user, password,
                 clock=time.time):
        self.host = host
        self.port = port
        self.base_topic = base_topic
        self.user = user
        self.password = password
        # NEW: function that returns "now". Tests can replace it.
        self.clock = clock
        self.values = {}
        # NEW: time of the last non-retained message (None = none yet).
        self.last_seen = None
        # NEW: status values, None until we have heard about them.
        self.dtu_online = None
        self.reachable = {}  # serial number -> True/False

    def handle_message(self, topic, payload, retained):
        # NEW: a fresh (non-retained) message proves OpenDTU is alive.
        if not retained:
            self.last_seen = self.clock()

        if topic.endswith("ac/power"):
            self.values["power"] = to_number(payload, 0, 100_000)
        elif topic.endswith("ac/yieldday"):
            self.values["yieldday"] = to_number(payload, 0, 10_000_000)
        # NEW: DTU status is the text "online" or "offline".
        elif topic.endswith("dtu/status"):
            self.dtu_online = payload.strip() == "online"
        # NEW: "<serial>/status/reachable" is "0" or "1".
        elif topic.endswith("/status/reachable"):
            serial = topic.split("/")[-3]
            self.reachable[serial] = payload.strip() == "1"

    async def read(self) -> Sample:
        now = self.clock()
        # Offline: DTU says so, or we heard nothing for 120 s.
        silent = self.last_seen is None or now - self.last_seen > 120
        online = not silent and self.dtu_online is not False
        # Asleep: we know about inverters and none is reachable.
        asleep = bool(self.reachable) and not any(self.reachable.values())
        return Sample(
            ts=now,
            # At night there is no power value (None, not 0).
            pv_power_w=None if asleep else self.values.get("power"),
            yield_day_wh=self.values.get("yieldday"),
            online=online,
            asleep=asleep,
        )

    async def run(self):
        reported = False
        while True:
            try:
                async with aiomqtt.Client(
                    hostname=self.host,
                    port=self.port,
                    username=self.user,
                    password=self.password,
                ) as client:
                    reported = False
                    await client.subscribe(f"{self.base_topic}/#")
                    async for message in client.messages:
                        self.handle_message(
                            str(message.topic),
                            message.payload.decode(errors="replace"),
                            message.retain,
                        )
            except aiomqtt.MqttError as e:
                if not reported:
                    log.warning("MQTT connection lost: %s", e)
                    reported = True
                await asyncio.sleep(5)


def from_env(env):
    # Settings come from environment variables, never from the code.
    return HoymilesMqtt(
        host=env["MQTT_HOST"],
        port=int(env.get("MQTT_PORT", "1883")),
        base_topic=env["MQTT_BASE_TOPIC"],
        user=env.get("MQTT_USER"),
        password=env.get("MQTT_PASSWORD"),
    )
