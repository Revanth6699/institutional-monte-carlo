import pytest
from backend.pricing.black_scholes import black_scholes


def test_invalid_option_rejected():
    with pytest.raises(ValueError):
        black_scholes(-1, 100, 1, 0.02, 0.2)
