import asyncio
import random
import time

import pytest

from display.drivers.fake_opendtu import (
    PEAK_W, SUNRISE_H, SUNSET_H, FakeInverter, energy_until, pv_power)
from display.drivers.hoymiles_mqtt import HoymilesMqtt


def local_ts(day, hour, minute=0):
    # Local time on a summer day, so the tests work in any time zone.
    return time.mktime((2026, 6, day, hour, minute, 0, 0, 0, -1))


NOON = local_ts(21, 12)
ONE_PM = local_ts(21, 13)
NIGHT = local_ts(21, 23)
NEXT_DAY = local_ts(22, 0, 30)

REACHABLE = "solar/114100000000/status/reachable"


def test_power_zero_at_night():
    assert pv_power(3.0) == 0
    assert pv_power(22.0) == 0


def test_power_peak_at_one_pm():
    assert pv_power(13.0) == pytest.approx(PEAK_W)


def test_power_within_bounds():
    assert all(0 <= pv_power(h / 10) <= PEAK_W for h in range(0, 240))


def test_messages_topics_in_order():
    inv = FakeInverter("solar", rng=random.Random(1))
    topics = [topic for topic, _ in inv.step(NOON)]
    assert topics == [
        "solar/dtu/status",
        REACHABLE,
        "solar/ac/power",
        "solar/ac/yieldday",
    ]


def test_night_not_reachable():
    msgs = dict(FakeInverter("solar").step(NIGHT))
    assert msgs[REACHABLE] == "0"
    assert msgs["solar/ac/power"] == "0.0"


def test_energy_until():
    full_day = PEAK_W * (SUNSET_H - SUNRISE_H) / 2  # area under sin^2
    assert energy_until(SUNRISE_H) == 0
    assert energy_until(3.0) == 0
    assert energy_until(13.0) == pytest.approx(full_day / 2)
    assert energy_until(SUNSET_H) == pytest.approx(full_day)
    assert energy_until(23.0) == pytest.approx(full_day)


def test_first_step_starts_with_the_yield_so_far():
    # Started at noon, the display should not claim 0 kWh for the day.
    msgs = dict(FakeInverter("solar", rng=random.Random(1)).step(NOON))
    assert float(msgs["solar/ac/yieldday"]) == pytest.approx(
        energy_until(12.0), abs=1)


def test_yield_accumulates_and_resets_at_midnight():
    inv = FakeInverter("solar", rng=random.Random(1))
    at_noon = float(dict(inv.step(NOON))["solar/ac/yieldday"])
    assert float(dict(inv.step(ONE_PM))["solar/ac/yieldday"]) > at_noon
    assert dict(inv.step(NEXT_DAY))["solar/ac/yieldday"] == "0"


def test_power_payload_stays_in_range_over_a_day():
    # Clouds must never push the value outside what the real driver accepts.
    inv = FakeInverter("solar", rng=random.Random(7))
    start = local_ts(21, 0)
    for minute in range(0, 24 * 60, 5):
        power = float(dict(inv.step(start + minute * 60))["solar/ac/power"])
        assert 0 <= power <= PEAK_W


def test_roundtrip_with_real_driver_day_and_night():
    # The fake messages go into the real driver, the same way MQTT would.
    inv = FakeInverter("solar", rng=random.Random(1))
    now = [1000.0]
    driver = HoymilesMqtt("localhost", 1883, "solar", None, None,
                          clock=lambda: now[0])

    inv.step(local_ts(21, 11))  # earlier step, so there is some yield
    for topic, payload in inv.step(NOON):
        driver.handle_message(topic, payload, False)
    day = asyncio.run(driver.read())
    assert day.state == "live"
    assert day.pv_power_w > 0

    for topic, payload in inv.step(NIGHT):
        driver.handle_message(topic, payload, False)
    night = asyncio.run(driver.read())
    assert night.state == "asleep"
    assert night.pv_power_w is None
    assert night.yield_day_wh > 0  # the day's yield stays visible at night


def free_port():
    # A port where nothing listens, so connecting fails like a missing broker.
    import socket
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def test_run_survives_missing_broker(caplog):
    from display.drivers.fake_opendtu import run

    async def go():
        with pytest.raises(TimeoutError):
            await asyncio.wait_for(run("127.0.0.1", free_port(), "fake"), 0.5)

    asyncio.run(go())
    assert "Mosquitto" in caplog.text


def test_clouds_drift_slowly_in_real_time():
    # At normal speed (one step per second) the value should move calmly,
    # and a sunny day should stay close to the clear-sky curve.
    inv = FakeInverter("solar", rng=random.Random(3))
    start = local_ts(21, 12)
    powers = [float(dict(inv.step(start + s))["solar/ac/power"])
              for s in range(3600)]
    jumps = [abs(b - a) for a, b in zip(powers, powers[1:])]
    assert max(jumps) <= 10  # about 1 % of the midday value
    clear = sum(pv_power(12 + s / 3600) for s in range(3600))
    assert sum(powers) >= 0.85 * clear
