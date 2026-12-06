from display.model import Sample


def test_state_live_by_default():
    assert Sample(ts=0.0).state == "live"


def test_offline_beats_asleep():
    assert Sample(ts=0.0, online=False, asleep=True).state == "offline"
    assert Sample(ts=0.0, asleep=True).state == "asleep"