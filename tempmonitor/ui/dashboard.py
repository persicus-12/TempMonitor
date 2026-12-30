"""Small, testable presentation models for the Stage 6.2 dashboard.

All values come from the existing snapshot; no polling, files, or network
requests are performed by this module.
"""
from collections import deque
import math


def number(value):
    """Treat unavailable, non-finite and malformed readings as missing."""
    try:
        if isinstance(value, bool):
            return None
        value = float(value)
        return value if math.isfinite(value) else None
    except (TypeError, ValueError, OverflowError):
        return None


def stale_limit(interval):
    """Allow missed samples and the normal collector's processing overhead."""
    return max(8.0, 3 * max(1, min(10, number(interval) or 2)))


def sample_age(timestamp, now):
    timestamp = number(timestamp)
    return None if timestamp is None else max(0.0, now - timestamp)


def dashboard_status(data, timestamp, now, config):
    """Return a status key, color role and sample age, not a health prediction."""
    age = sample_age(timestamp, now)
    if not data or age is None:
        return "waiting", "muted", age
    if age > stale_limit(config.get("interval")):
        return "stale", "warn", age
    if data.get("cpu_thr") or data.get("gpu_thr"):
        return "throttling", "bad", age
    temps = [number(data.get(key)) for key in ("cpu", "gpu")]
    ram = number((data.get("ram") or {}).get("pct"))
    hot = number(config.get("color_hot")) or 80
    warm = number(config.get("color_warm")) or 60
    if any(v is not None and v >= hot for v in temps):
        return "hot", "bad", age
    ram_limit = number(config.get("alerts", {}).get("ram_limit")) or 90
    if ram is not None and ram >= ram_limit:
        return "memory", "warn", age
    if (None in temps or ram is None or data.get("collection_errors")
            or data.get("gpu_thr_status") != "inactive"):
        return "partial", "warn", age
    if any(v >= warm for v in temps):
        return "warm", "warn", age
    return "live", "good", age


def active_network(adapters):
    """Select the most active adapter reporting at least one valid rate.

    A real zero is valid; absent directions stay None and are never plotted as
    zero. Do not mix interfaces when an adapter changes.
    """
    candidates = []
    for adapter in adapters or ():
        rates = tuple(number(adapter.get(key)) for key in ("down", "up"))
        rates = tuple(v if v is not None and v >= 0 else None for v in rates)
        if all(v is None for v in rates):
            continue
        candidates.append((str(adapter.get("name") or "—"), *rates))
    return max(candidates, key=lambda a: sum(v or 0 for v in a[1:]), default=None)


class NetworkTrend:
    """Bounded in-memory history of the displayed adapter, sampled once per
    published snapshot, with breaks for unavailable data and collection gaps.
    """

    def __init__(self, maximum=60):
        self.samples = deque(maxlen=maximum)
        self.adapter = None
        self.last_timestamp = None

    def update(self, timestamp, adapter, interval):
        timestamp = number(timestamp)
        if timestamp is None or timestamp == self.last_timestamp:
            return False
        previous = self.last_timestamp
        self.last_timestamp = timestamp
        if previous is not None and timestamp < previous:
            self.samples.clear()
        if adapter is None:
            if self.samples:
                self.samples.append((timestamp, None, None))
            return True
        name, down, up = adapter
        if name != self.adapter:
            self.samples.clear()
            self.adapter = name
        elif previous is not None and timestamp - previous > stale_limit(interval):
            self.samples.append((timestamp, None, None))
        self.samples.append((timestamp, down, up))
        return True
