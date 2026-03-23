"""Token-bucket rate limiter for HireFlow."""

import threading
import time


class RateLimiter:
    """Token-bucket rate limiter.

    Args:
        rate: Number of tokens added per second.
        capacity: Maximum number of tokens in the bucket.
    """

    def __init__(self, rate: float, capacity: int | None = None) -> None:
        self.rate = rate
        self.capacity = float(capacity if capacity is not None else int(rate))
        self._tokens = self.capacity
        self._last_refill = time.monotonic()
        self._lock = threading.Lock()

    def _refill(self) -> None:
        now = time.monotonic()
        elapsed = now - self._last_refill
        self._tokens = min(self.capacity, self._tokens + elapsed * self.rate)
        self._last_refill = now

    def acquire(self, tokens: float = 1.0, blocking: bool = True) -> bool:
        """Acquire tokens from the bucket.

        Args:
            tokens: Number of tokens to consume.
            blocking: If True, block until tokens are available.

        Returns:
            True if tokens were acquired, False if non-blocking and unavailable.
        """
        while True:
            with self._lock:
                self._refill()
                if self._tokens >= tokens:
                    self._tokens -= tokens
                    return True
            if not blocking:
                return False
            # Sleep until enough tokens should be available
            time.sleep(tokens / self.rate)

    def wait(self) -> None:
        """Block until one token is available, then consume it."""
        self.acquire(1.0, blocking=True)
