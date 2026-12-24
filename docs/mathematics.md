# Calculation model

Use T in kelvin, resistance R in ohms and natural logarithms. Convert Celsius
by adding 273.15. T25 is 298.15 K.

## Thermistor models

For a single beta in kelvin, evaluate

```text
ln(R) = ln(R25) + beta × (1/T − 1/T25)
```

For each B(25/T) pair, apply the same equation to that temperature and beta.
Add (25 °C, R25) once. Use at least two other distinct temperatures.
For direct calibration, supply at least three distinct temperature/resistance
pairs. Resistance must decrease with increasing temperature.

Fit the three-term Steinhart–Hart equation with x = ln(R).

```text
1/T = A + B x + C x³
```

Scale each design column (1, x, x³) to unit norm before solving by SVD
least squares. Reject a deficient rank or a smallest-to-largest singular
value ratio below 1e-10. Three independent points determine a curve.
Additional points receive equal weight in inverse temperature. The fit
can then differ from R25. Direct coefficient input bypasses the fit.

The RMS and maximum absolute errors compare predicted temperatures with
calibration temperatures. A tiny residual on three points gives little
information about accuracy between or beyond those points. The app warns
when generated rows extend beyond the fitted range.

## Inversion and divider

Solve for x on an increasing branch of inverse temperature, where
B + 3 C x² is positive. The linear case uses (1/T − A)/B.
For a cubic, calibration points identify the NTC branch to use. The
solver rejects extrapolation beyond that branch, even when another
mathematical root exists. For direct coefficients, the solution must be
unambiguous across the requested range. The solver bisects in log space
for 64 iterations and verifies relative residuals within 1e-12. Reject unsupported floating-point ranges and nondecreasing
NTC resistance.

Assume the ADC reference drives the divider and the ADC input draws
negligible current. For fixed resistor F and NTC resistance R, use

```text
NTC on top      Vref — R — ADC — F — GND      fraction = F / (R + F)
NTC on bottom   Vref — F — ADC — R — GND      fraction = R / (R + F)
raw counts = fraction × (2^bits − 1)
```

Round to the nearest integer with halves upward, or choose floor or ceil.
Values within 32 floating-point spacings at full scale of an integer or
half count snap to that boundary to stabilize numerical ties. Equal
resistances at 13 bits give 4095.5 before rounding and 4096 by default.
With two positive resistances the ideal voltage is strictly between
ground and Vref. Even near a rail, floor stays below full scale and ceil
stays above zero. Quantization may map adjacent rows to the same count.

## Sampling and limitations

Use an ascending decimal grid with a positive step, then reverse it for
descending output. Include the upper bound only if it lands on the grid.
Limit the table to 1,000,000 rows. Use ordinary decimal inputs with up to
15 fractional digits and 10 integer digits. Adjacent temperatures must
remain distinguishable in kelvin at double precision.

The model does not compensate for reference mismatch, resistor tolerance,
thermistor self-heating, sensor aging, ADC loading, offset, gain error or
nonlinearity. Validate the complete circuit against independent measurements.

## ADC diagnostics

Span is the highest count minus the lowest count. Utilization is
100 × span / (2^bits − 1). For each adjacent pair, sensitivity equals
the absolute difference in quantized counts divided by the positive
temperature step in °C. The panel shows the first interval in table
order for each extreme. This measures average response over a step,
not temperature accuracy. A repeated interval has zero count difference.
A one-row table has zero span and no intervals, so sensitivity shows N/A.
