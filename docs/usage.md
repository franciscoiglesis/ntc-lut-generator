# Using NTC LUT Generator

## Portable downloads

Use the [release page](https://github.com/franciscoiglesis/ntc-lut-generator/releases/latest) to download the executable or ZIP for your CPU and the matching `SHA256SUMS`. Compare the digest of the original download with the line for its exact filename. Stop if they differ. A matching checksum detects damage or a mismatched file. It does not certify the publisher.

| System | Example checksum command |
| --- | --- |
| Windows PowerShell | `Get-FileHash .\ntc-lut-1.1.0-windows-x64.exe -Algorithm SHA256` |
| Linux | `sha256sum ntc-lut-1.1.0-linux-x86_64` |
| macOS | `shasum -a 256 ntc-lut-1.1.0-macos-arm64.zip` |

The app never changes the system PATH. Use the following paths in place of `ntc-lut` in the examples below, or choose a shorter filename on Windows and Linux.

**Windows x64** opens a console when launched from Explorer. In PowerShell, use the executable directly.

```powershell
.\ntc-lut-1.1.0-windows-x64.exe generate --beta 3950 --format csv
```

The executable has no Authenticode certificate. [Microsoft SmartScreen](https://learn.microsoft.com/windows/apps/package-and-deploy/smartscreen-reputation) or local policy may warn or block it. Follow your organization's policy.

**Linux** uses a single ELF with a bundled Python runtime. It dynamically links to the host glibc (2.28 or newer) and zlib. This release targets glibc distributions. It needs a writable temporary directory where libraries can be loaded. On a system with a `noexec` temporary filesystem, set `TMPDIR` to a private directory on an executable filesystem before running the program.

```sh
chmod +x ntc-lut-1.1.0-linux-arm64
./ntc-lut-1.1.0-linux-arm64 generate --beta 3950 --format csv
```

Use the x86_64 download on Intel or AMD. When a file manager runs the ELF without a terminal, the app tries a compatible desktop terminal. Some file managers disable executable launches. Running the command above from your own terminal is the reliable fallback.

**macOS 15 or later** opens Terminal.app when launched from Finder. Keep the app bundle intact. The app is signed ad hoc and has not been notarized. Review [Apple's guidance on downloaded apps](https://support.apple.com/en-us/102445) if Gatekeeper blocks it. From the folder containing the unzipped app, run the embedded CLI directly.

```sh
"./NTC LUT Generator.app/Contents/MacOS/ntc-lut" generate --beta 3950 --format csv
```

The portable builds also accept `--licenses` to print bundled notices and `--self-test` to exercise the interface and sample calculation without opening a window or saving a table. Use `--version` to identify the build when reporting a problem.

## Terminal workflow

Run `ntc-lut` in a terminal. Choose a thermistor model, enter the data and
review the divider and temperature range. Use Tab and Shift+Tab to move,
Enter to activate a control and Escape to close a dialog. The mouse also works.
Use **+ Add point** and **×** to edit beta or calibration rows.

| Key | Action |
|---|---|
| F1 | Open the quick guide |
| F2 | Recalculate the table |
| F3 | Choose an export format, preview it and save |
| F4 | Restore the example settings |
| F5 | Switch between settings and results on terminals narrower than 88 columns |
| Ctrl+Q | Quit |

Inputs are in ohms, degrees Celsius and kelvin for beta. The initial example
runs automatically. Editing a value dims the previous result and disables
export until regeneration. Scroll the table to inspect up to 500 rows.
ADC diagnostics cover all rows. Compare the minimum and maximum sensitivity
intervals to identify where the same temperature change produces fewer counts.
Yellow repeated counts indicate adjacent temperatures with identical ADC codes.
Export always includes every row.
Save as starts in the current user’s Documents folder. The app creates
that folder on save if missing. Changing format updates the suggested
filename while retaining your folder. Custom filenames stay as entered.
The export preview shows up to ten rows. To overwrite an existing file,
choose **Replace** after the first save attempt.

## CLI

Run `ntc-lut --version` or `ntc-lut generate --help`. With no command and
no interactive terminal, the program prints help. Supply one model per run.

```sh
# Single beta, with an explicit nominal resistance
ntc-lut generate --beta 3950 --r25 10000 --format csv

# Beta pairs referenced to 25 °C
ntc-lut generate --beta-pair 50 3380 --beta-pair 85 3434 --verbose

# Measured (°C, Ω) values
ntc-lut generate --point 0 33620 --point 25 10000 --point 50 3588 --format python

# Steinhart–Hart A, B and C for resistance in ohms
ntc-lut generate --coefficients 0.00086883 0.00025472 1.78064e-7 --format csv
```

| Option | Meaning and default |
|---|---|
| `--r25` | Nominal resistance at 25 °C, 10000 Ω for beta models only |
| `--fixed-resistor` | Fixed resistance, 10000 Ω |
| `--adc-bits` | Resolution from 1 to 32, default 13 |
| `--orientation` | NTC connected to the reference (`top`, default) or ground (`bottom`) |
| `--rounding` | `nearest` (half up), `floor` or `ceil` |
| `--start-c`, `--stop-c`, `--step-c` | Lower bound −10, upper bound 85, positive step 5 |
| `--order` | `ascending` by default, or `descending` |
| `--format` | `c` by default, `python` or `csv` |
| `--name` | C or Python variable, default `ntc_lut`. Start with an ASCII letter and use letters, digits and underscores. Avoid keywords and library symbols. C names must also work in C++ headers. |
| `--progmem` | Store the C array in AVR flash. Read it with the matching avr-libc accessor. |
| `--output`, `-o` | Destination file. Defaults to standard output. |
| `--force` | Allow replacing an existing destination |
| `--verbose` | Report table size and available fit statistics to standard error |

Warnings and errors also use standard error. Exit status 0 means success,
1 means an I/O failure and 2 means invalid input. Use a destination in an
existing writable directory. On Linux and macOS, exclusive file creation
requires a filesystem that supports hard links. When exporting to removable
media without hard-link support, save locally first and copy the file.

## Export examples

```sh
ntc-lut generate --beta 3950 --name probe --format c -o probe.h
ntc-lut generate --beta 3950 --name probe --format python -o probe.py
ntc-lut generate --beta 3950 --format csv -o probe.csv
```

C headers include fixed-width integer types. Use `probe[i]` for counts
at `probe_start_c + i * probe_step_c`. Python uses the same names.
Descending tables carry a negative step and start at the last generated
temperature. CSV contains the header `temp_C,counts` and one pair per row.
The resistance column is for inspection in the terminal.

## AVR flash storage

Use a C header with `--progmem` for an AVR target with avr-libc.

```sh
ntc-lut generate --beta 3950 --adc-bits 12 --name probe --progmem -o probe.h
```

The header includes `<avr/pgmspace.h>`. For a 12-bit table, read a
16-bit value from flash with `pgm_read_word(&probe[i])`. Choose the
accessor to match the array element width.

| ADC bits | C element | AVR accessor |
| --- | --- | --- |
| 1–8 | `uint8_t` | `pgm_read_byte` |
| 9–16 | `uint16_t` | `pgm_read_word` |
| 17–32 | `uint32_t` | `pgm_read_dword` |

Check available flash and addressing limits on your target before
selecting a large number of rows.
