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
    def __init__(self, host, port, base_topic, user, password):
        self.host = host
        self.port = port
        self.base_topic = base_topic
        self.user = user
        self.password = password
        self.values = {}

    def handle_message(self, topic, payload, retained):
        if topic.endswith("ac/power"):
            self.values["power"] = to_number(payload, 0, 100_000)
        elif topic.endswith("ac/yieldday"):
            self.values["yieldday"] = to_number(payload, 0, 10_000_000)

    async def read(self) -> Sample:
        return Sample(
            ts=time.time(),
            pv_power_w=self.values.get("power"),
            yield_day_wh=self.values.get("yieldday"),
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
