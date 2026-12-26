"""Simulate a three-phase canary rollout with automatic rollback."""

import random

PHASES = [(0.95, 0.05), (0.70, 0.30), (0.00, 1.00)]  # (v1 share, v2 share)
ROLLBACK_THRESHOLD = 0.05
REQUESTS_PER_PHASE = 100


def run_phase(rng, v1_share: float, v2_error_rate: float, requests: int):
    """Return how many requests v2 received, and how many of them failed."""
    v2_requests = errors = 0
    for _ in range(requests):
        if rng.random() >= v1_share:
            v2_requests += 1
            errors += rng.random() < v2_error_rate
    return v2_requests, errors


def rollout(
    seed: int = 42,
    v2_error_rate: float = 0.02,
    requests: int = REQUESTS_PER_PHASE,
    log=lambda message: None,
) -> str:
    rng = random.Random(seed)
    for number, (v1_share, v2_share) in enumerate(PHASES, start=1):
        sent, errors = run_phase(rng, v1_share, v2_error_rate, requests)
        rate = errors / sent if sent else 0.0
        log(f"Phase {number}: v1={v1_share:.0%} v2={v2_share:.0%}")
        log(f"  v2_requests={sent} v2_error_rate={rate:.2%}")
        if rate > ROLLBACK_THRESHOLD:
            return "ROLLED_BACK"
    return "PROMOTED"


if __name__ == "__main__":
    print("OUTCOME:", rollout(log=print))
