"""Battery manager: low-battery alerts from reported percent (V3)."""
from .protocol import LOW_BATTERY_PERCENT


class BatteryManager:
    def __init__(self, low_percent=LOW_BATTERY_PERCENT):
        if not 0 <= low_percent <= 100:
            raise ValueError("low_percent must be within 0-100")
        self.low_percent = low_percent
        self.levels = {}
        self.alerts = []

    def update(self, role, percent):
        if percent is None:
            return None
        percent = max(0, min(100, int(round(float(percent)))))
        self.levels[role] = percent
        alert = percent < self.low_percent
        if alert:
            self.alerts.append((role, percent))
            del self.alerts[:-50]   # keep the log bounded
        return {"role": role, "percent": percent, "low": alert}

    def status(self):
        return {"levels": dict(self.levels),
                "low": [r for r, p in self.levels.items()
                        if p < self.low_percent]}
