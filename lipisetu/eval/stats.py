"""Statistics over needs. Every array has one value per need, and all use a fixed seed."""

from collections.abc import Callable, Mapping, Sequence
from functools import lru_cache

import numpy as np

SEED = 20270111
ROUNDS = 10_000


@lru_cache(maxsize=8)
def _resampling_weights(n: int) -> np.ndarray:
    """One row per round: how often each need was drawn, divided by n. Every call with the same n
    uses the same rounds, so paired values stay paired."""
    drawn = np.random.default_rng(SEED).multinomial(n, np.full(n, 1 / n), size=ROUNDS)
    return drawn / n


@lru_cache(maxsize=8)
def _random_signs(n: int) -> np.ndarray:
    return np.random.default_rng(SEED).choice([-1.0, 1.0], size=(ROUNDS, n))


def bootstrap_ci(
    values: Sequence[np.ndarray],
    statistic: Callable[..., np.ndarray] = lambda means: means,
    level: float = 0.95,
) -> tuple[float, float]:
    """Percentile interval of a statistic of the means of paired arrays.

    bootstrap_ci([a])                         mean of a
    bootstrap_ci([a, b], lambda a, b: a - b)  difference of means
    """
    weights = _resampling_weights(len(values[0]))
    results = statistic(*(weights @ np.asarray(v, dtype=float) for v in values))
    results = results[np.isfinite(results)]
    if not len(results):
        return float("nan"), float("nan")
    tail = (1 - level) / 2 * 100
    low, high = np.percentile(results, [tail, 100 - tail])
    return float(low), float(high)


def paired_randomization(a: np.ndarray, b: np.ndarray) -> float:
    """Two-sided p-value for equal means: how often random swaps give a difference this large."""
    difference = np.asarray(a, dtype=float) - np.asarray(b, dtype=float)
    observed = abs(difference.sum())
    # The tolerance keeps rounding from turning an equal sum into a smaller one.
    extreme = np.abs(_random_signs(len(difference)) @ difference) >= observed - 1e-9
    return float((extreme.sum() + 1) / (ROUNDS + 1))


def holm(p_values: Mapping[str, float]) -> dict[str, float]:
    """Holm-Bonferroni adjusted p-values for one family of tests."""
    adjusted, highest = {}, 0.0
    ordered = sorted(p_values.items(), key=lambda item: item[1])
    for i, (name, p) in enumerate(ordered):
        highest = max(highest, min(1.0, p * (len(ordered) - i)))
        adjusted[name] = highest
    return adjusted


def kendall_tau(a: Sequence[float], b: Sequence[float]) -> float:
    """Tau-b between two score lists for the same systems. NaN if one list is constant."""
    from scipy.stats import kendalltau

    return float(kendalltau(a, b).statistic)
