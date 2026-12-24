"""Ideal ratiometric voltage divider and ADC quantization."""

import numpy as np
from numpy.typing import NDArray

from .models import AdcDiagnostics, Floats, Sensitivity, Settings
from .thermistor import positive


def adc_counts(resistance: Floats, settings: Settings) -> NDArray[np.uint32]:
    positive(settings.fixed_ohm, "Fixed resistance")
    if not 1 <= settings.bits <= 32:
        raise ValueError("ADC resolution must be between 1 and 32 bits.")
    if settings.orientation not in ("top", "bottom"):
        raise ValueError("NTC position must be top or bottom.")
    # Scale before adding to avoid overflowing the divider denominator.
    scale = np.maximum(resistance, settings.fixed_ohm)
    ntc, fixed = resistance / scale, settings.fixed_ohm / scale
    lower = fixed if settings.orientation == "top" else ntc
    full_scale = (1 << settings.bits) - 1
    raw = (lower / (ntc + fixed)) * full_scale
    # Stabilize exact integer and half-count ties after model inversion.
    half = np.rint(2 * raw) / 2
    raw = np.where(abs(half - raw) <= 32 * np.spacing(float(full_scale)), half, raw)
    match settings.rounding:
        case "nearest":
            rounded = np.floor(raw + 0.5)
        case "floor":
            # Both legs are strictly positive, even when floating point
            # arithmetic or tie correction lands exactly on a supply rail.
            rounded = np.minimum(np.floor(raw), full_scale - 1)
        case "ceil":
            rounded = np.maximum(np.ceil(raw), 1)
        case _:
            raise ValueError("Unknown rounding mode.")
    return np.clip(rounded, 0, full_scale).astype(np.uint32)


def analyze_adc(counts: NDArray[np.uint32], settings: Settings) -> AdcDiagnostics:
    """Measure the quantized response on the full, uniformly spaced grid."""
    low, high = int(counts.min()), int(counts.max())
    utilization = 100 * (high - low) / ((1 << settings.bits) - 1)
    delta = np.abs(np.diff(counts.astype(np.int64)))

    def sensitivity(index: int) -> Sensitivity:
        return Sensitivity(int(delta[index]) / float(settings.step), index)

    return AdcDiagnostics(
        low, high, utilization,
        sensitivity(int(delta.argmin())) if delta.size else None,
        sensitivity(int(delta.argmax())) if delta.size else None,
        int(np.count_nonzero(delta == 0)),
    )
