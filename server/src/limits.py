"""A token bucket: each caller has some requests saved up, and gets new ones steadily."""
import time


class Limit:
    def __init__(self, per_minute: int, burst: int):
        self.per_second = per_minute / 60
        self.burst = burst
        self.buckets: dict[object, tuple[float, float]] = {}

    def take(self, who) -> bool:
        """Uses one request. False means: too many, try again later."""
        now = time.monotonic()
        if len(self.buckets) > 10_000:
            self.forget_full(now)
        left, since = self.buckets.get(who, (self.burst, now))
        left = min(self.burst, left + (now - since) * self.per_second)
        allowed = left >= 1
        self.buckets[who] = (left - 1 if allowed else left, now)
        return allowed

    def forget_full(self, now):
        """A bucket that is full again says nothing, so it needn't be remembered."""
        self.buckets = {who: (left, since) for who, (left, since) in self.buckets.items()
                        if left + (now - since) * self.per_second < self.burst}
