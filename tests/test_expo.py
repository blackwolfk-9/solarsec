import pytest

from display.expo import configure, parse_speed


def test_parse_speed_default():
    assert parse_speed(None) == 1.0


def test_parse_speed_value():
    assert parse_speed("60") == 60.0
    assert parse_speed("3600") == 3600.0  # one day in 24 seconds


@pytest.mark.parametrize("bad", ["abc", "0", "-5", "nan", "inf", "3601"])
def test_parse_speed_rejects(bad):
    with pytest.raises(SystemExit, match="FAKE_SPEED must be a number > 0"):
        parse_speed(bad)


def test_configure_never_uses_the_real_topic():
    # Fake values must not end up in the topic of the real OpenDTU.
    env = {"MQTT_BASE_TOPIC": "solar", "MQTT_HOST": "broker.local"}
    configure(env)
    assert env["MQTT_BASE_TOPIC"] == "fake"
    assert env["MQTT_HOST"] == "broker.local"


def test_configure_defaults():
    env = {}
    assert configure(env) == 1.0
    assert env["MQTT_HOST"] == "localhost"
