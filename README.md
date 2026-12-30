# <img src="tools/portable/icon.svg" width="44" alt=""> NTC LUT Generator

Turn an NTC thermistor datasheet or a set of resistance measurements into a **temperature → ADC count** lookup table. Inspect the useful ADC range, spot indistinguishable temperatures, and export a **C header**, **Python module** or **CSV** for your project.

[User guide](docs/usage.md) · [Equations](docs/mathematics.md) · [Release notes](https://github.com/franciscoiglesis/ntc-lut-generator/releases/tag/v1.1.0) · [Apache 2.0](LICENSE)

## Download v1.1.0

Choose one portable download. Python and the app's dependencies are included. You can move the app or remove it without an installer.

| System | Download | Start |
| --- | --- | --- |
| Windows x64 | [Windows EXE][windows] | Double-click the executable. |
| Linux x86-64 | [Linux ELF][linux] | Give it execute permission, then run it in a terminal. |
| Linux ARM64 | [Linux ELF for ARM][linux-arm] | Use this build on a 64-bit ARM system. |
| Mac with Apple silicon | [macOS ZIP][mac-arm] | Unzip and open **NTC LUT Generator.app**. |
| Mac with Intel processor | [macOS ZIP for Intel][mac-intel] | Unzip and open **NTC LUT Generator.app**. |

[windows]: https://github.com/franciscoiglesis/ntc-lut-generator/releases/download/v1.1.0/ntc-lut-1.1.0-windows-x64.exe
[linux]: https://github.com/franciscoiglesis/ntc-lut-generator/releases/download/v1.1.0/ntc-lut-1.1.0-linux-x86_64
[linux-arm]: https://github.com/franciscoiglesis/ntc-lut-generator/releases/download/v1.1.0/ntc-lut-1.1.0-linux-arm64
[mac-arm]: https://github.com/franciscoiglesis/ntc-lut-generator/releases/download/v1.1.0/ntc-lut-1.1.0-macos-arm64.zip
[mac-intel]: https://github.com/franciscoiglesis/ntc-lut-generator/releases/download/v1.1.0/ntc-lut-1.1.0-macos-x86_64.zip

**Linux** requires glibc 2.28 or newer, zlib and a temporary directory that permits execution. No FUSE mount is needed. Run `uname -m` to check the CPU. For example, on x86-64 run these commands in the download directory.

```sh
chmod +x ntc-lut-1.1.0-linux-x86_64
./ntc-lut-1.1.0-linux-x86_64
```

**Windows and macOS** may warn or block the first launch. The EXE is unsigned and the Mac app targets macOS 15 or later with an ad hoc signature without Apple notarization. [Check the SHA-256 digest and platform requirements](docs/usage.md#portable-downloads) before opening a download.

## Try the example

The terminal opens with a 10 kΩ thermistor, two datasheet beta values and a 13-bit ADC. Change a parameter and press **F2** to recalculate. Press **F3** to preview and save the table in Documents or another folder. **F5** switches panels on small screens. **Ctrl+Q** exits.

![NTC LUT Generator showing 20 temperatures, 68.32% ADC utilization and the least sensitive interval at 80–85 °C](docs/terminal.png)

## From a datasheet to a C header

For automation, replace `ntc-lut` in the examples with the [path to your downloaded program](docs/usage.md#portable-downloads). Use the same program for the interactive view and scripts.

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

## Build from source

For development, use Python 3.11 or newer in an activated virtual environment. Run `python -m pip install -e ".[dev]"` at the repository root, then `ntc-lut` or `python -m ntc_lut`. See [the build and release guide](docs/architecture.md#portable-builds) for native packaging.

## More information

- [Controls, CLI options, Python export and AVR flash storage](docs/usage.md)
- [Architecture, development and tests](docs/architecture.md)
- [Changelog](CHANGELOG.md) and [Apache License 2.0](LICENSE)

## License

Unless otherwise stated, this project is licensed under
Apache-2.0 for software and firmware, and CERN-OHL-P-2.0
for hardware designs and associated manufacturing files,
where applicable.

Third-party materials retain their respective licenses.

## Disclaimer

This project and its accompanying materials are provided “as is”, without warranties of any kind, express or implied, including warranties of accuracy, reliability, safety, or fitness for a particular purpose.

You are responsible for assessing whether the project is suitable for your intended use, testing it under the expected conditions, and putting appropriate safeguards in place. Consider the consequences of failure or misuse, especially where people, property, or data could be at risk.

To the fullest extent permitted by applicable law, the authors and contributors disclaim liability for any loss, injury, or damage arising from the use, misuse, modification, distribution, or inability to use this project or anything derived from it. This includes personal injury, property damage, data loss, and financial loss.

This notice does not modify the applicable license terms, override separate written agreements, or limit any rights or obligations that cannot be waived by law.
