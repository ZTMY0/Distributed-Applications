"""Politiques de fiabilité côté client (TP 6.2)."""

import random
import time
from dataclasses import dataclass


@dataclass(frozen=True)
class RetryPolicy:
    timeout: float
    max_retries: int
    base_delay: float
    max_delay: float
    jitter: bool
    retryable_statuses: tuple[int, ...]
    use_idempotency_key: bool = False


POLICIES = {
    "auth_login": RetryPolicy(5, 1, 1.0, 5.0, True, (502, 503, 504)),
    "auth_verify": RetryPolicy(3, 2, 0.5, 4.0, True, (502, 503, 504)),
    "auth_logout": RetryPolicy(5, 1, 1.0, 5.0, True, (502, 503, 504)),
    "documents_get": RetryPolicy(10, 2, 1.0, 8.0, True, (500, 502, 503, 504)),
    "documents_post": RetryPolicy(15, 0, 0, 0, False, (), use_idempotency_key=True),
    "documents_put": RetryPolicy(15, 1, 1.0, 8.0, True, (502, 503, 504)),
    "documents_delete": RetryPolicy(10, 1, 1.0, 5.0, True, (502, 503, 504)),
    "search_query": RetryPolicy(8, 2, 1.0, 6.0, True, (502, 503)),
}


def execute_with_policy(func, policy: RetryPolicy):
    """
    Exécute func() selon la politique de retry.
    func retourne (status_code, body, headers_dict).
    """
    status = None
    body = None
    headers = {}

    for attempt in range(policy.max_retries + 1):
        status, body, headers = func()

        if status is not None and status < 500 and status != 429:
            return status, body, headers

        if status == 429:
            wait = float(headers.get("Retry-After", "30"))
            print(f"  ⏳ Rate limited. Attente {wait}s…")
            time.sleep(wait)
            continue

        if attempt == policy.max_retries:
            print(f"  💀 Abandon après {policy.max_retries + 1} tentatives")
            return status, body, headers

        if status is not None and status >= 500 and status not in policy.retryable_statuses:
            return status, body, headers

        delay = min(policy.base_delay * (2 ** attempt), policy.max_delay)
        wait = random.uniform(0, delay) if policy.jitter else delay
        print(
            f"  🔄 Tentative {attempt + 1}/{policy.max_retries} "
            f"échouée (status={status}). Retry dans {wait:.1f}s…"
        )
        time.sleep(wait)

    return status, body, headers
