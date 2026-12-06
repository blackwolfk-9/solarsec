import asyncio

from display.drivers.hoymiles_mqtt import to_number


def test_to_number_valid():
    assert to_number("42.5", 0, 100000) == 42.5
    assert to_number("0", 0, 100000) == 0.0


def test_to_number_rejects_text():
    assert to_number("abc", 0, 100000) is None


def test_to_number_rejects_nan():
    assert to_number("nan", 0, 100000) is None


def test_to_number_rejects_negative():
    assert to_number("-1", 0, 100000) is None


def test_to_number_rejects_too_large():
    assert to_number("999999999", 0, 100000) is None

from display.drivers.hoymiles_mqtt import HoymilesMqtt


def make_driver():
    return HoymilesMqtt("localhost", 1883, "solar", None, None)


def test_handle_message_stores_power():
    d = make_driver()
    d.handle_message("solar/ac/power", "123.4", False)
    assert d.values["power"] == 123.4


def test_handle_message_ignores_unknown_topic():
    d = make_driver()
    d.handle_message("solar/other/thing", "5", False)
    assert d.values == {}


def test_handle_message_discards_garbage():
    d = make_driver()
    d.handle_message("solar/ac/power", "abc", False)
    assert d.values["power"] is None


def make_driver_with_clock():
    now = [1000.0]  # mutable, so the test can move time forward
    d = HoymilesMqtt("localhost", 1883, "solar", None, None,
                     clock=lambda: now[0])
    return d, now


def test_live():
    d, now = make_driver_with_clock()
    d.handle_message("solar/ac/power", "100", False)
    d.handle_message("solar/123/status/reachable", "1", False)
    s = asyncio.run(d.read())
    assert s.state == "live"


def test_night():
    d, now = make_driver_with_clock()
    d.handle_message("solar/ac/yieldday", "5000", False)
    d.handle_message("solar/123/status/reachable", "0", False)
    s = asyncio.run(d.read())
    assert s.state == "asleep"
    assert s.pv_power_w is None
    assert s.yield_day_wh == 5000  # stays


def test_dtu_offline():
    d, now = make_driver_with_clock()
    d.handle_message("solar/ac/power", "100", False)
    d.handle_message("solar/dtu/status", "offline", False)
    assert asyncio.run(d.read()).state == "offline"


def test_silence():
    d, now = make_driver_with_clock()
    d.handle_message("solar/ac/power", "100", False)
    now[0] += 121  # 121 seconds pass without messages
    assert asyncio.run(d.read()).state == "offline"


def test_garbage_value_is_none():
    d, now = make_driver_with_clock()
    d.handle_message("solar/ac/power", "abc", False)
    assert asyncio.run(d.read()).pv_power_w is None


def test_retained_is_not_alive():
    d, now = make_driver_with_clock()
    d.handle_message("solar/ac/power", "100", True)  # retained
    assert asyncio.run(d.read()).state == "offline"