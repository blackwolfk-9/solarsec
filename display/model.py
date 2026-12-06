from dataclasses import dataclass


@dataclass
class Sample:
    ts: float
    pv_power_w: float | None = None
    yield_day_wh: float | None = None
    online: bool = True
    asleep: bool = False

    @property
    def state(self) -> str:
        if not self.online:
            return "offline"
        if self.asleep:
            return "asleep"
        return "live"