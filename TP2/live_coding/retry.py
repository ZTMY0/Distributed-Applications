"""Retry avec backoff exponentiel — Séance 6 live coding (Exemple 3)."""

import random
import time

from client import api_request


def request_with_retry(
    func,
    max_retries=4,
    base_delay=1.0,
    max_delay=30.0,
    retryable_statuses=(500, 502, 503, 504),
):
    """
    Appelle func() avec retry + backoff exponentiel + jitter.

    func() doit retourner (status_code, response_body).
    """
    status = None
    body = None

    for attempt in range(max_retries + 1):
        status, body = func()

        if status is not None and status < 500 and status != 429:
            return status, body

        if status == 429:
            wait = 30.0
            print(f"  ⏳ Rate limited. Attente {wait}s…")
            time.sleep(wait)
            continue

        if attempt == max_retries:
            print(f"  💀 Abandon après {max_retries + 1} tentatives")
            return status, body

        if status is not None and status not in retryable_statuses and status >= 500:
            return status, body

        delay = min(base_delay * (2 ** attempt), max_delay)
        jittered_delay = random.uniform(0, delay)

        print(
            f"  🔄 Tentative {attempt + 1}/{max_retries} "
            f"échouée (status={status}). "
            f"Retry dans {jittered_delay:.1f}s…"
        )
        time.sleep(jittered_delay)

    return status, body


if __name__ == "__main__":
    def call_health():
        return api_request(
            "GET",
            "http://127.0.0.1:8080/health",
            timeout=5,
        )

    status, body = request_with_retry(call_health)
    print(f"Résultat final : {status} → {body}")
