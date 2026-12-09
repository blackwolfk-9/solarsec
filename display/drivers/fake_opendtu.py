import asyncio
import logging
import math
import random
import time

import aiomqtt

log = logging.getLogger(__name__)

# A made-up inverter for the expo. It produces the same MQTT messages as
# OpenDTU, so the real driver and the page run unchanged.

# A sunny summer day, so the display shows "Live" during expo hours.
SUNRISE_H = 6.0
SUNSET_H = 20.0
# Peak power just below what the HM-800 at CODE can deliver.
PEAK_W = 780.0
# Fake serial number in the Hoymiles format.
SERIAL = "114100000000"


def pv_power(hour):
    # Bell curve between sunrise and sunset, highest in the middle (13:00).
    if not (SUNRISE_H <= hour <= SUNSET_H):
        return 0.0
    x = (hour - SUNRISE_H) / (SUNSET_H - SUNRISE_H)
    return PEAK_W * math.sin(math.pi * x) ** 2



def energy_until(hour):
    # Wh a clear day has produced from sunrise until this hour
    # (the area under pv_power). Used as the starting value of the yield.
    hour = min(max(hour, SUNRISE_H), SUNSET_H)
    x = (hour - SUNRISE_H) / (SUNSET_H - SUNRISE_H)
    area = x / 2 - math.sin(2 * math.pi * x) / (4 * math.pi)
    return PEAK_W * (SUNSET_H - SUNRISE_H) * area

class FakeInverter:
    def __init__(self, base_topic, rng=None):
        self.base_topic = base_topic
        # Tests pass their own random generator to get the same clouds.
        self.rng = rng or random.Random()
        self.clouds = 1.0  # 1.0 = clear sky, 0.3 = heavy clouds
        self.yield_wh = 0.0
        self.last_ts = None

    def step(self, sim_ts):
        # One update at simulated time sim_ts. Returns (topic, payload) pairs.
        now = time.localtime(sim_ts)
        hour = now.tm_hour + now.tm_min / 60 + now.tm_sec / 3600

        # Clouds change with simulated time, not with every step: they
        # drift back to clear sky within about 30 minutes, and random dips
        # grow with the time that has passed. So the value moves calmly at
        # normal speed and still shows clouds in the time-lapse.
        minutes = 0.0 if self.last_ts is None else (sim_ts - self.last_ts) / 60
        self.clouds += (1.0 - self.clouds) * min(1.0, minutes / 30)
        self.clouds += self.rng.gauss(0, 0.02) * math.sqrt(minutes)
        self.clouds = min(1.0, max(0.3, self.clouds))
        power = pv_power(hour) * self.clouds

        if self.last_ts is None:
            # First step: start with what the day has produced so far,
            # so a display started at noon does not show 0 kWh.
            self.yield_wh = energy_until(hour)
        else:
            # New day: the daily yield starts again at 0.
            if time.localtime(self.last_ts).tm_yday != now.tm_yday:
                self.yield_wh = 0.0
            hours = (sim_ts - self.last_ts) / 3600
            self.yield_wh += power * hours
        self.last_ts = sim_ts

        base = self.base_topic
        return [
            (f"{base}/dtu/status", "online"),
            # At night the inverter sleeps and is not reachable.
            (f"{base}/{SERIAL}/status/reachable", "1" if power > 0 else "0"),
            (f"{base}/ac/power", f"{power:.1f}"),
            (f"{base}/ac/yieldday", f"{self.yield_wh:.0f}"),
        ]


async def run(host, port, base_topic, user=None, password=None,
              speed=1.0, interval=1.0):
    # Send fake values to the broker, once per interval, until cancelled.
    # speed > 1 runs the simulated day faster (60 = one day in 24 minutes).
    inverter = FakeInverter(base_topic)
    start = time.time()
    reported = False
    while True:
        try:
            async with aiomqtt.Client(
                hostname=host,
                port=port,
                username=user,
                password=password,
            ) as client:
                reported = False
                log.info("Fake OpenDTU sending to %s:%s (speed x%g)",
                         host, port, speed)
                while True:
                    sim_ts = start + (time.time() - start) * speed
                    for topic, payload in inverter.step(sim_ts):
                        await client.publish(topic, payload, retain=False)
                    await asyncio.sleep(interval)
        except aiomqtt.MqttError as e:
            # Same pattern as the real driver: warn once, retry every 5 s.
            if not reported:
                log.warning("Cannot reach MQTT broker at %s:%s "
                            "(is Mosquitto running?): %s", host, port, e)
                reported = True
            await asyncio.sleep(5)
