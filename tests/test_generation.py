from decimal import Decimal

import pytest

from ntc_lut.exporters import format_table
from ntc_lut.generator import generate
from ntc_lut.models import BetaPairs, Calibration, Coefficients, Settings, SingleBeta


def test_decimal_grid_and_order():
    settings = Settings(start=Decimal("0"), stop=Decimal("0.0007"),
                        step=Decimal("0.0002"), order="descending")
    table = generate(SingleBeta(10000, 3950), settings)
    rows = format_table(table, "csv").splitlines()
    assert [row.split(",")[0] for row in rows] == ["temp_C", "0.0006", "0.0004", "0.0002", "0.0000"]
    assert "Repeated" in table.warnings[0]


def test_invalid_inputs():
    for model in (SingleBeta(0, 3950), SingleBeta(10000, float("nan")),
                  BetaPairs(10000, ((50, 3380), (50, 3434))),
                  BetaPairs(10000, ((50, 3380), (50.000001, 3380))),
                  Calibration(((0, 100), (25, 200), (50, 300))),
                  Coefficients(0, 0, 0), Coefficients(0, 1e-8, -1e-9)):
        with pytest.raises(ValueError):
            generate(model)
    for settings in (Settings(step=Decimal("0")), Settings(start=Decimal("-273.15")),
                     Settings(step=Decimal("0.000001")), Settings(bits=33), Settings(fixed_ohm=-1)):
        with pytest.raises(ValueError):
            generate(SingleBeta(10000, 3950), settings)


def test_source_formats():
    for bits, width in ((8, 8), (13, 16), (17, 32), (32, 32)):
        table = generate(SingleBeta(10000, 3950), Settings(bits=bits))
        assert f"uint{width}_t" in format_table(table, "c")
        assert table.counts.max() < 2**bits
    compile(format_table(table, "python"), "output.py", "exec")
    with pytest.raises(ValueError):
        format_table(table, "python", "def")
    for name in ("a-b", "int16_t", "UINT8_MAX", "class", "main"):
        with pytest.raises(ValueError):
            format_table(table, "c", name)
    assert format_table(table, "c", "sensor").splitlines()[0] != format_table(table, "c", "Sensor").splitlines()[0]
