"""NTC fitting and inversion in log-resistance space."""

import math
import sys

import numpy as np

from .models import BetaPairs, Calibration, Coefficients, Fit, Floats, Model, SingleBeta

T25 = 298.15
LOG_MIN = math.log(sys.float_info.min)
LOG_MAX = math.log(sys.float_info.max)


def positive(value: float, name: str) -> None:
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f"{name} must be finite and positive.")


def fit_model(model: BetaPairs | Calibration) -> Fit:
    if isinstance(model, BetaPairs):
        positive(model.r25_ohm, "R25")
        if len(model.pairs) < 2:
            raise ValueError("Enter at least two beta pairs.")
        temps, beta = np.array(model.pairs, dtype=float).T
        if not np.all(np.isfinite(beta) & (beta > 0)):
            raise ValueError("Beta values must be finite and positive.")
        temps = np.append(temps, 25.0)
    else:
        if len(model.points) < 3:
            raise ValueError("Enter at least three calibration points.")
        temps, resistance = np.array(model.points, dtype=float).T
        if not np.all(np.isfinite(resistance) & (resistance > 0)):
            raise ValueError("Resistances must be finite and positive.")

    if not np.all(np.isfinite(temps) & (temps > -273.15)):
        raise ValueError("Calibration temperatures must be finite and above absolute zero.")
    if np.unique(temps).size != temps.size:
        if isinstance(model, BetaPairs) and np.count_nonzero(temps == 25) > 1:
            raise ValueError("Omit 25 °C from beta pairs. R25 already defines that point.")
        raise ValueError("Use distinct temperatures for all points.")
    inverse = 1 / (temps + 273.15)
    if isinstance(model, BetaPairs):
        x = math.log(model.r25_ohm) + np.append(beta * (inverse[:-1] - 1 / T25), 0)
    else:
        x = np.log(resistance)
    if np.any((x < LOG_MIN) | (x > LOG_MAX)) or np.any(np.diff(x[np.argsort(temps)]) >= 0):
        raise ValueError("NTC resistance must be representable and decrease with temperature.")

    matrix = np.column_stack((np.ones_like(x), x, x**3))
    scale = np.linalg.norm(matrix, axis=0)
    solution, _, rank, singular = np.linalg.lstsq(matrix / scale, inverse, rcond=None)
    if rank < 3 or singular[-1] < singular[0] * 1e-10:
        raise ValueError("Unstable fit. Use more widely separated calibration points.")
    A, B, C = solution / scale
    if np.min(B + 3 * C * x**2) <= 0 or (x.min() < 0 < x.max() and B <= 0):
        raise ValueError("The fitted curve is not an NTC across the calibration range.")
    predicted = matrix @ (solution / scale)
    if np.any(predicted <= 0):
        raise ValueError("Fit predicts a nonphysical temperature.")
    error = 1 / predicted - (temps + 273.15)
    return Fit(Coefficients(A, B, C), np.sqrt(np.mean(error**2)), np.max(abs(error)),
               min(temps), max(temps))


def invert(coefficients: Coefficients, target: Floats, reference_ohm: float | None = None) -> Floats:
    """Find the unique increasing branch of inverse temperature versus ln(R)."""
    A, B, C = coefficients.A, coefficients.B, coefficients.C
    if not all(map(math.isfinite, (A, B, C))):
        raise ValueError("Coefficients must be finite.")
    if C == 0:
        positive(B, "Linear coefficient B")
        x = (target - A) / B
        if not np.allclose(A + B * x, target, rtol=1e-12, atol=0):
            raise ValueError("Cannot resolve the linear model at this precision.")
        return x

    def curve(x: Floats | float) -> Floats | float:
        return A + x * (B + C * x * x)

    branches = [(LOG_MIN, LOG_MAX)]
    if C < 0:
        positive(B, "Coefficient B for negative C")
        edge = math.sqrt(-B / (3 * C))
        branches = [(max(-edge, LOG_MIN), min(edge, LOG_MAX))]
    elif B < 0:
        edge = math.sqrt(-B / (3 * C))
        branches = [(LOG_MIN, -edge), (edge, LOG_MAX)]
        # The fit was checked for positive slope across all samples. One
        # reference therefore identifies its branch, even when extrapolating.
        if reference_ohm is not None:
            anchor = math.log(reference_ohm)
            branches = [(a, b) for a, b in branches if a <= anchor <= b]

    low, high = target.min(), target.max()
    candidates = [(a, b) for a, b in branches if a < b and curve(a) < high and low < curve(b)]
    if len(candidates) != 1:
        raise ValueError("No unique NTC solution. Check the model and temperature range.")
    a, b = candidates[0]
    if low <= curve(a) or high >= curve(b):
        raise ValueError("The requested range extends beyond the NTC branch. Narrow the interval.")
    left, right = np.full_like(target, a), np.full_like(target, b)
    for _ in range(64):
        middle = (left + right) / 2
        below = curve(middle) < target
        left = np.where(below, middle, left)
        right = np.where(below, right, middle)
    x = (left + right) / 2
    if not np.allclose(curve(x), target, rtol=1e-12, atol=0):
        raise ValueError("Steinhart-Hart inversion did not converge.")
    return x


def resistance_for(model: Model, temps_c: Floats) -> tuple[Floats, Fit | None]:
    inverse = 1 / (temps_c + 273.15)
    fit = None
    if isinstance(model, SingleBeta):
        positive(model.r25_ohm, "R25")
        positive(model.beta_k, "Beta")
        x = math.log(model.r25_ohm) + model.beta_k * (inverse - 1 / T25)
    elif isinstance(model, Coefficients):
        x = invert(model, inverse)
    else:
        fit = fit_model(model)
        reference = model.r25_ohm if isinstance(model, BetaPairs) else model.points[0][1]
        x = invert(fit.coefficients, inverse, reference)
    if not np.all((x >= LOG_MIN) & (x <= LOG_MAX)):
        raise ValueError("Resistance outside floating-point range.")
    return np.exp(x), fit
