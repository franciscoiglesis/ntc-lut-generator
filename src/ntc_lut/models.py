"""Shared inputs and results. Resistances are in ohms."""

from dataclasses import dataclass
from decimal import Decimal

import numpy as np
from numpy.typing import NDArray

Floats = NDArray[np.float64]
Points = tuple[tuple[float, float], ...]


@dataclass(frozen=True)
class SingleBeta:
    r25_ohm: float
    beta_k: float


@dataclass(frozen=True)
class BetaPairs:
    r25_ohm: float
    pairs: Points


@dataclass(frozen=True)
class Calibration:
    points: Points


@dataclass(frozen=True)
class Coefficients:
    A: float
    B: float
    C: float


Model = SingleBeta | BetaPairs | Calibration | Coefficients


@dataclass(frozen=True)
class Settings:
    fixed_ohm: float = 10_000
    bits: int = 13
    orientation: str = "top"
    rounding: str = "nearest"
    start: Decimal = Decimal("-10")
    stop: Decimal = Decimal("85")
    step: Decimal = Decimal("5")
    order: str = "ascending"


@dataclass(frozen=True)
class Fit:
    coefficients: Coefficients
    rms_c: float
    max_c: float
    low_c: float
    high_c: float


@dataclass(frozen=True)
class Sensitivity:
    counts_per_c: float
    interval: int


@dataclass(frozen=True)
class AdcDiagnostics:
    low: int
    high: int
    utilization: float
    minimum: Sensitivity | None
    maximum: Sensitivity | None
    repeats: int


@dataclass(frozen=True)
class Table:
    settings: Settings
    temps_c: Floats
    resistance: Floats
    counts: NDArray[np.uint32]
    fit: Fit | None
    warnings: tuple[str, ...]
    adc: AdcDiagnostics

    @property
    def step(self) -> Decimal:
        return self.settings.step if self.settings.order == "ascending" else -self.settings.step

    def temperature(self, index: int) -> Decimal:
        offset = index if self.step > 0 else len(self.counts) - 1 - index
        return self.settings.start + self.settings.step * offset
