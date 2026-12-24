# Changelog

## 1.0.0 — 2026-12-24

First public release of NTC LUT Generator.

- Generate temperature-indexed ADC tables from a single beta value, multiple B(25/T) values, measured resistances or Steinhart–Hart coefficients.
- Configure 1–32 bit ADCs, both voltage divider orientations, decimal temperature steps and three rounding modes.
- Inspect fit residuals, ADC utilization, sensitivity and repeated counts in the terminal.
- Export C headers with optional AVR flash storage, Python modules and CSV files interactively or from scripts.
