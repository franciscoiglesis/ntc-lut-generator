# NTC LUT Generator

[Download v1.0.0](https://github.com/franciscoiglesis/ntc-lut-generator/releases/tag/v1.0.0) · [User guide](docs/usage.md) · [Equations](docs/mathematics.md) · [CI](https://github.com/franciscoiglesis/ntc-lut-generator/actions/workflows/ci.yml) · [Apache 2.0](LICENSE)

Generate **temperature → ADC count** lookup tables for NTC thermistors. Start with a datasheet or measured resistances, check how much of the ADC range your divider uses, then export a **C header**, **Python module** or **CSV**.

Use the interactive terminal app to compare resistor values, or run the same calculation from a build script. The generated C header needs no Python runtime on the device.

![NTC LUT Generator showing a 13-bit divider, a table of 20 temperatures and the least sensitive interval at 80–85 °C](docs/terminal.png)

## Install and run

Use **Python 3.11 or newer** on Linux, macOS or Windows. In an activated virtual environment, install the wheel directly from GitHub Releases.

```sh
python -m pip install https://github.com/franciscoiglesis/ntc-lut-generator/releases/download/v1.0.0/ntc_lut_generator-1.0.0-py3-none-any.whl
ntc-lut
```

<details>
<summary>Set up a virtual environment or install from source</summary>

On Linux and macOS, run

```sh
python3 -m venv .venv
source .venv/bin/activate
```

On Windows in PowerShell, run

```powershell
py -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
```

To install from a checkout or unpacked source archive, run `python -m pip install .` from its root. You can also start the app with `python -m ntc_lut`.

</details>

The app opens with a working example. Edit the thermistor, divider and temperature range, press **F2** to generate, then **F3** to export. On narrow terminals, **F5** switches panels. Press **F1** for help.

## From a datasheet to a C header

Suppose you have a 10 kΩ NTC with β = 3950 K, a 10 kΩ fixed resistor and a 12-bit ADC. First match the divider to your circuit.

| Wiring from supply to ground | Option | As temperature rises |
| --- | --- | --- |
| Vref — NTC — ADC input — fixed resistor — GND | `--orientation top` (default) | Counts rise |
| Vref — fixed resistor — ADC input — NTC — GND | `--orientation bottom` | Counts fall |

Generate five thresholds from 15 °C through 35 °C in 5 °C steps.

```sh
ntc-lut generate --beta 3950 --adc-bits 12 --start-c 15 --stop-c 35 --step-c 5 --name probe -o probe.h
```

Both `--r25` and `--fixed-resistor` default to 10 kΩ. Here is the table in `probe.h`.

```c
static const double probe_start_c = 15;
static const double probe_step_c = 5;
static const uint16_t probe[] = {
    1585, 1817, 2048, 2270, 2481
};
```

Index `i` corresponds to `probe_start_c + i * probe_step_c` °C. For example, `probe[2]` is the expected reading at 25 °C. The two resistances are equal there, so the ideal reading is 2047.5 counts, rounded to **2048**.

Use `--force` to replace an existing file. Run `ntc-lut generate --help` to see all options.

## Choose a thermistor model

Supply one model per command. Resistances are in ohms.

| What you have | Example arguments for `ntc-lut generate` |
| --- | --- |
| Nominal resistance and one beta value | `--r25 10000 --beta 3950` |
| Two or more B(25/T) values | `--beta-pair 50 3380 --beta-pair 85 3434` |
| Steinhart–Hart coefficients | `--coefficients 0.00086883 0.00025472 1.78064e-7` |
| Three or more measured °C and Ω pairs | `--point 0 33620 --point 25 10000 --point 50 3588` |

To reproduce the screenshot as CSV, run

```sh
ntc-lut generate --beta-pair 50 3380 --beta-pair 85 3434 --format csv --verbose
```

This produces 20 rows from −10 to 85 °C. The counts span 1556 to 7152, or **68.32%** of the 13-bit range. Diagnostics and warnings go to standard error, so standard output stays valid CSV.

## Check the result before using it

- **Extrapolation** means some rows fall outside the reference temperatures. In the screenshot, the lowest reference is 25 °C. Check the colder rows against measured data.
- **Repeated counts** mean the ADC cannot distinguish some adjacent rows. Try a larger temperature step or higher ADC resolution.
- **Sensitivity** measures counts per degree over each step. The example changes by 26.6 counts/°C near 85 °C and 78.2 counts/°C near 15 °C. A small fit residual alone does not establish measurement accuracy.

The model assumes an ideal divider powered from the ADC reference. Verify your circuit across its operating range. See [calculation limits](docs/mathematics.md) for the effects left out of the model.

## More information

- [Controls, CLI options, Python export and AVR flash storage](docs/usage.md)
- [Architecture, development and tests](docs/architecture.md)
- [Changelog](CHANGELOG.md) and [Apache License 2.0](LICENSE)
