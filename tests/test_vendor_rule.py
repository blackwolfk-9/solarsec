from pathlib import Path

import pytest

from display import drivers
from display.drivers.hoymiles_mqtt import HoymilesMqtt

DISPLAY = Path(__file__).parent.parent / "display"

# Our rule from CLAUDE.md: vendor knowledge lives only in display/drivers/.
# These files are the vendor neutral part. expo.py is left out on purpose,
# it exists only to start the fake OpenDTU.
NEUTRAL_FILES = ["app.py", "web.py", "model.py", "index.html"]
VENDOR_WORDS = ["hoymiles", "opendtu", "mqtt"]


@pytest.mark.parametrize("name", NEUTRAL_FILES)
def test_no_vendor_words_outside_drivers(name):
    text = (DISPLAY / name).read_text().lower()
    found = [word for word in VENDOR_WORDS if word in text]
    assert found == [], f"{name} mentions {found}, that belongs in drivers/"


def test_load_builds_the_driver_from_the_environment():
    driver = drivers.load({
        "MQTT_HOST": "broker.local",
        "MQTT_BASE_TOPIC": "solar",
        "MQTT_USER": "someone",
    })
    assert isinstance(driver, HoymilesMqtt)
    assert driver.host == "broker.local"
    assert driver.port == 1883  # default when MQTT_PORT is not set
    assert driver.base_topic == "solar"
    assert driver.user == "someone"
    assert driver.password is None


def test_load_needs_host_and_topic():
    with pytest.raises(KeyError):
        drivers.load({})
