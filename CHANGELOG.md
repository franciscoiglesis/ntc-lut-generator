# Changelog

## 1.1.1 — Unreleased

Add licensing details and a disclaimer to the README.

## 1.1.0 — 2026-12-24

Download one portable app for your system. Python is included. The calculation, command-line options and export formats are unchanged.

- **Windows x64** — Open the EXE or run it in PowerShell. The executable is unsigned.
- **Linux x86-64 and ARM64** — Run `chmod +x` on the downloaded file, then run it from a terminal. Requires glibc 2.28+, zlib and an executable temporary directory.
- **macOS Apple silicon and Intel** — Unzip and open the app to launch Terminal. The app is signed ad hoc without Apple notarization.

The downloads include a new thermistor icon on Windows and macOS, version metadata, `--licenses` and an offline `--self-test`. This release also fixes an intermittent error when closing the export dialog after a successful save.

Compare your download with `SHA256SUMS` before opening it. See the [download guide](https://github.com/franciscoiglesis/ntc-lut-generator/blob/v1.1.0/docs/usage.md#portable-downloads) for commands, security prompts and troubleshooting.

## 1.0.0 — 2026-12-24

First public release of NTC LUT Generator.

- Generate temperature-indexed ADC tables from a single beta value, multiple B(25/T) values, measured resistances or Steinhart–Hart coefficients.
- Configure 1–32 bit ADCs, both voltage divider orientations, decimal temperature steps and three rounding modes.
- Inspect fit residuals, ADC utilization, sensitivity and repeated counts in the terminal.
- Export C headers with optional AVR flash storage, Python modules and CSV files interactively or from scripts.
