from backend.pricing.asian_options import price_asian_mc
from backend.pricing.barrier_options import price_barrier_mc
from backend.pricing.black_scholes import black_scholes
from backend.pricing.european_options import price_european_mc
from backend.pricing.greeks import black_scholes_greeks, finite_difference_greeks
from backend.pricing.pricing_validation import validate_barrier_in_out_parity


def test_put_call_price_positive():
    assert black_scholes(100, 100, 1, 0.03, 0.2) > 0
    assert black_scholes_greeks(100, 100, 1, 0.03, 0.2)["gamma"] > 0


def test_mc_close_to_analytic():
    r = price_european_mc(100, 100, 1, 0.03, 0.2, paths=80000, seed=4)
    assert abs(r["price"] - r["analytical_price"]) < 0.25


def test_asian_and_barrier_mc_are_finite():
    asian = price_asian_mc(100, 100, 1, 0.03, 0.2, paths=2000, steps=20, seed=1)
    barrier = price_barrier_mc(100, 100, 1, 0.03, 0.2, 120, paths=2000, steps=20, seed=1, continuous=True)
    assert asian["price"] >= 0 and barrier["price"] >= 0 and "control_variate" in asian and "control_variate" in barrier


def test_odd_path_counts_are_supported():
    assert price_european_mc(100, 100, 1, 0.03, 0.2, paths=1001)["paths"] == 1001
    assert price_asian_mc(100, 100, 1, 0.03, 0.2, paths=1001, steps=12)["paths"] == 1001
    assert price_barrier_mc(100, 100, 1, 0.03, 0.2, 120, paths=1001, steps=12, continuous=True)["paths"] == 1001


def test_barrier_in_out_parity():
    r = validate_barrier_in_out_parity(
        spot=100, strike=100, maturity=1, rate=0.03, volatility=0.2, barrier=120, paths=5000, steps=30, seed=12
    )
    assert r["absolute_parity_error_vs_vanilla_mc"] < 1e-10


def test_finite_difference_greeks():
    result = finite_difference_greeks(lambda s: (s - 100) ** 2, 100)
    assert abs(result["delta"]) < 1e-8 and abs(result["gamma"] - 2) < 1e-5
