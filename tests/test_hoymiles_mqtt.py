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
    