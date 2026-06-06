#!/usr/bin/env python3
"""
Rate limiter par fenêtre glissante — démo DoS mitigation (STRIDE : Denial of Service).
"""

import time
from collections import defaultdict, deque


class RateLimiter:
    """Limite le nombre de requêtes par client sur une fenêtre temporelle."""

    def __init__(self, max_requests: int = 5, window_seconds: float = 10.0):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._requests: dict[str, deque[float]] = defaultdict(deque)

    def is_allowed(self, client_id: str) -> bool:
        now = time.time()
        window = self._requests[client_id]

        while window and window[0] < now - self.window_seconds:
            window.popleft()

        if len(window) >= self.max_requests:
            return False

        window.append(now)
        return True

    def remaining(self, client_id: str) -> int:
        now = time.time()
        window = self._requests[client_id]
        while window and window[0] < now - self.window_seconds:
            window.popleft()
        return max(0, self.max_requests - len(window))


if __name__ == "__main__":
    limiter = RateLimiter(max_requests=3, window_seconds=5.0)
    client = "192.168.1.100"

    print("🛡️ Démo rate limiter (max 3 req / 5s)")
    for i in range(6):
        allowed = limiter.is_allowed(client)
        status = "✅ autorisé" if allowed else "🚫 bloqué (429)"
        print(f"  Requête {i + 1} : {status} — reste {limiter.remaining(client)}")
        time.sleep(0.3)
