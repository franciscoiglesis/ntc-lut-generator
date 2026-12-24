"""Validated generation pipeline shared by both interfaces."""

import numpy as np

from .adc import adc_counts, analyze_adc
from .models import Floats, Model, Settings, Table
from .thermistor import resistance_for

MAX_ROWS = 1_000_000


def temperature_grid(settings: Settings) -> Floats:
    start, stop, step = settings.start, settings.stop, settings.step
    for value in (start, stop, step):
        if not value.is_finite() or value.as_tuple().exponent < -15 or value.adjusted() > 9:
            raise ValueError("Use finite temperatures and steps with up to 15 decimal places and 10 integer digits.")
    if float(start) <= -273.15 or stop < start or step <= 0:
        raise ValueError("Use start above absolute zero, stop ≥ start and step > 0.")
    if stop - start >= step * MAX_ROWS:
        raise ValueError("The table exceeds 1,000,000 rows.")
    size = int((stop - start) // step) + 1
    temps_c = np.fromiter((start + step * i for i in range(size)), dtype=float, count=size)
    if np.any(np.diff(temps_c + 273.15) <= 0):
        raise ValueError("Step too small to resolve at this temperature.")
    if settings.order == "descending":
        return temps_c[::-1]
    if settings.order != "ascending":
        raise ValueError("Unknown table order.")
    return temps_c


def generate(model: Model, settings: Settings = Settings()) -> Table:
    temps_c = temperature_grid(settings)
    try:
        with np.errstate(divide="raise", over="raise", invalid="raise"):
            resistance, fit = resistance_for(model, temps_c)
            counts = adc_counts(resistance, settings)
    except (FloatingPointError, OverflowError, np.linalg.LinAlgError) as exc:
        raise ValueError("Numerical range exceeded. Check the model and interval.") from exc
    if np.any(np.diff(resistance) * np.sign(np.diff(temps_c)) >= 0):
        raise ValueError("Cannot resolve decreasing NTC resistance over this interval.")
    warnings = []
    if fit and (temps_c.min() < fit.low_c or temps_c.max() > fit.high_c):
        warnings.append(f"Extrapolation outside {fit.low_c:g} to {fit.high_c:g} °C.")
    adc = analyze_adc(counts, settings)
    if adc.repeats:
        warnings.append("Repeated ADC counts. Increase resolution or temperature step.")
    return Table(settings, temps_c, resistance, counts, fit, tuple(warnings), adc)
