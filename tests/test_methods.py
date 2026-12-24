"""Run: python -m tests.test_methods  (or pytest)"""
import numpy as np

from src.methods import _bs_arrays


def _triangle(n=10, speed=None):
    """Paid = incurred x settled share; the same development in every accident year unless `speed` says otherwise."""
    share = np.linspace(0.4, 1.0, n)
    inc = np.outer(np.linspace(100, 190, n), np.linspace(1.0, 1.4, n))
    P, I = np.full((n, n), np.nan), np.full((n, n), np.nan)
    for i in range(n):
        for k in range(n - i):
            s = share[k] if speed is None else min(1.0, share[k] + speed * i)
            I[i, k], P[i, k] = inc[i, k], inc[i, k] * s
    return P, I


def test_no_speed_change_means_no_adjustment():
    P, I = _triangle()
    out = _bs_arrays(P, I)
    assert np.allclose(out["factors_reported"], out["factors_restated"])


def test_faster_settlement_lowers_factors():
    P, I = _triangle(speed=0.012)
    out = _bs_arrays(P, I)
    assert (out["factors_restated"][:4] < out["factors_reported"][:4]).all()


if __name__ == "__main__":
    test_no_speed_change_means_no_adjustment(); test_faster_settlement_lowers_factors(); print("ok")
