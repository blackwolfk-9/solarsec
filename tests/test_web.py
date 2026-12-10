import json

from display.model import Sample
from display.web import to_json


def test_json_has_fields_and_state():
    data = json.loads(to_json(Sample(ts=1.0, pv_power_w=120.0)))
    assert data["pv_power_w"] == 120.0
    assert data["state"] == "live"


def test_real_data_is_not_marked_as_demo():
    assert json.loads(to_json(Sample(ts=1.0)))["demo"] is False


def test_expo_data_is_marked_as_demo():
    assert json.loads(to_json(Sample(ts=1.0), demo=True))["demo"] is True


def test_missing_power_stays_null():
    # At night there is no value. It must arrive as null, not as 0.
    data = json.loads(to_json(Sample(ts=1.0, asleep=True)))
    assert data["pv_power_w"] is None
