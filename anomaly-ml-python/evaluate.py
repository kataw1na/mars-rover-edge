"""
Compare each model with the weighted vote on simulated readings.

Readings use the same ranges and fault types as edge-core-go/internal/generator/sensor.go:
about 10% of them have one sensor out of range.

Usage: python evaluate.py
"""

import numpy as np

from inference import ANOMALY_THRESHOLD, WEIGHTS, ZSCORE_THRESHOLD, _load_ensemble

N = 20_000
FAULT_RATE = 0.10


def simulate(rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """Return N readings (temperature, methane, radiation) and which ones are faulty."""
    X = np.column_stack([
        rng.uniform(-90.0, 30.0, N),
        rng.uniform(0.3, 0.7, N),
        rng.uniform(180.0, 280.0, N),
    ])
    faulty = rng.random(N) < FAULT_RATE
    sensor = rng.integers(0, 3, N)
    for column, (low, high) in enumerate([(45.0, 95.0), (1.5, 3.0), (500.0, 900.0)]):
        rows = faulty & (sensor == column)
        X[rows, column] = rng.uniform(low, high, rows.sum())
    return X, faulty


def main() -> None:
    ensemble = _load_ensemble()
    X, faulty = simulate(np.random.default_rng(1))

    stats = ensemble["zscore_stats"]
    flags = {
        "isolation_forest": ensemble["if_model"].predict(X) == -1,
        "lof": ensemble["lof_model"].predict(X) == -1,
        "zscore": (np.abs((X - stats["mean"]) / stats["std"]) > ZSCORE_THRESHOLD).any(axis=1),
    }
    score = sum(WEIGHTS[name] * hit for name, hit in flags.items())
    flags["weighted vote"] = score > ANOMALY_THRESHOLD

    print(f"{N} readings, {faulty.sum()} with a fault\n")
    print(f"{'model':<18}{'faults caught':>15}{'false alarms':>15}")
    for name, hit in flags.items():
        caught = (hit & faulty).sum() / faulty.sum()
        print(f"{name:<18}{caught:>14.1%}{(hit & ~faulty).sum():>15}")


if __name__ == "__main__":
    main()
