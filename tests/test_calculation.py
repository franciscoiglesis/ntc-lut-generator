from decimal import Decimal

import numpy as np
import pytest

from ntc_lut.generator import generate
from ntc_lut.models import BetaPairs, Calibration, Coefficients, Settings, SingleBeta


def test_single_beta_and_quantization():
    model = SingleBeta(4700, 3950)
    for rounding, expected in (("nearest", 4096), ("floor", 4095), ("ceil", 4096)):
        result = generate(model, Settings(fixed_ohm=4700, rounding=rounding))
        assert result.resistance[7] == pytest.approx(4700)
        assert result.counts[7] == expected
    linear = Coefficients(1/298.15 - np.log(4700)/3950, 1/3950, 0)
    np.testing.assert_allclose(generate(linear).resistance, result.resistance)
    # A finite positive divider never reaches either rail before rounding.
    for rounding, fixed, expected in (("floor", 1e22, 8190), ("ceil", 1e-12, 1)):
        table = generate(model, Settings(fixed_ohm=fixed, rounding=rounding))
        assert np.all(table.counts == expected)


def test_calibration_and_inversion():
    A, B, C = 1.1e-3, 2.3e-4, 8.7e-8
    x = np.log([35000, 18000, 10000, 2200])
    temps = 1 / (A + B*x + C*x**3) - 273.15
    table = generate(Calibration(tuple(zip(temps, np.exp(x)))))
    assert table.fit.max_c < 1e-9
    assert table.fit.coefficients.C == pytest.approx(C)
    x = np.log(table.resistance)
    np.testing.assert_allclose(1 / (A + B*x + C*x**3), table.temps_c + 273.15, rtol=1e-12)


def test_calibration_stays_on_measured_branch():
    model = Calibration(((25, 10000), (50, 5000), (85, 1500)))
    result = generate(model)
    np.testing.assert_allclose(result.resistance[[7, 12, 19]], [10000, 5000, 1500])
    # Only the other root reaches 125 °C. It predicts microohms at 25 °C.
    with pytest.raises(ValueError, match="NTC branch"):
        generate(model, Settings(stop=Decimal("125")))
    with pytest.raises(ValueError, match="unique NTC"):
        generate(result.fit.coefficients)


def test_divider_orientations():
    model = BetaPairs(10000, ((50, 3380), (85, 3434)))
    for orientation, endpoints, sign in (("top", [1556, 7152], 1), ("bottom", [6635, 1039], -1)):
        result = generate(model, Settings(orientation=orientation))
        assert result.counts[[0, -1]].tolist() == endpoints
        assert len(result.counts) == 20 and result.counts.max() <= 8191
        assert np.all(sign * np.diff(result.counts.astype(float)) > 0)
        assert "Extrapolation" in result.warnings[0]
        adc = result.adc
        assert adc.utilization == pytest.approx(68.32, abs=0.005)
        assert adc.minimum.counts_per_c == 26.6
        assert adc.maximum.counts_per_c == 78.2
        assert result.temps_c[adc.minimum.interval] == 80
        assert result.temps_c[adc.maximum.interval] == 15


def test_adc_intervals():
    model = BetaPairs(10000, ((50, 3380), (85, 3434)))
    descending = generate(model, Settings(order="descending")).adc
    assert descending.minimum.interval == 0 and descending.minimum.counts_per_c == 26.6
    coarse = generate(model, Settings(bits=8, step=Decimal("1")))
    assert coarse.adc.repeats == 1
    assert coarse.temps_c[coarse.adc.minimum.interval] == 80
    single = generate(model, Settings(stop=Decimal("-10"))).adc
    assert single.minimum is single.maximum is None
    assert single.utilization == single.repeats == 0
