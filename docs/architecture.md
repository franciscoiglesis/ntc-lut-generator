# Architecture

Both interfaces build immutable model and settings records. The generator
returns an in-memory table with temperatures, resistances, counts, optional
fit diagnostics and warnings. Each exporter consumes that same result.

```mermaid
flowchart LR
    T[Textual workbench] --> G[Generator]
    C[CLI] --> G
    G --> R[Thermistor model]
    R --> D[Divider and ADC]
    D --> L[Table]
    L --> P[Preview]
    L --> E[Exporters]
    E --> F[File or stdout]
```

## Responsibilities

- `models.py` defines input records, units, fit statistics and the table.
- `thermistor.py` fits and inverts the model. `adc.py` calculates the voltage ratio, quantizes it and summarizes the full ADC response.
- `generator.py` validates the decimal grid, coordinates computation and reports quality warnings.
- `exporters.py` formats text, stages output beside the destination and creates or replaces the final file atomically.
- `cli.py` handles arguments, exit codes and output selection. It loads Textual only in interactive mode.
- `tui/app.py` runs generation in a worker thread. A revision counter discards results when inputs change. `tui/widgets.py` owns inputs and dialogs. Styling lives in `styles.tcss`.

## Development

Create and activate a Python 3.11+ virtual environment. From the project root run

```sh
python -m pip install -e ".[dev]"
python -m pytest -q
python -m build
```

Keep numerical functions independent of the UI and file system. Test changes
against physical invariants and small end-to-end examples. See the
[calculation notes](mathematics.md) for numerical assumptions.

## Portable builds

The terminal program remains the single entry point for interactive and batch use. The packaging wrapper handles desktop startup, license output and a headless interface check. It delegates normal commands to the existing CLI. The macOS bundle launches the same console executable in Terminal through a small native Swift helper.

The release workflow builds with CPython 3.13.18, uv 0.14.0 and the pinned portable requirements. From a checkout on the target CPU, run the following command with uv installed. On macOS, install Xcode command line tools for Swift and signing.

```sh
uv run --no-project --isolated --managed-python --python 3.13.18 --with-requirements tools/portable/requirements.txt --with . python tools/portable/build.py
```

The result is in `dist/portable/`. Run `python tools/portable/verify.py PATH_TO_DOWNLOAD` on the target OS. The check copies or unpacks the actual download outside the checkout, removes Python from the child's PATH and exercises the CLI, interactive workbench and exports. For Linux releases, use the workflow's native manylinux_2_28 containers to avoid inheriting a newer glibc requirement from a developer workstation.

The PyInstaller specification includes the Textual stylesheet, lazy widgets, package version and third-party notices. It excludes local installer records and optional graphics modules. One-file builds extract libraries to a temporary directory at launch. Windows version resources and the Mac property list use the version from `pyproject.toml`. Both icon formats come from the same SVG.

## Release checks

1. Update the project version, changelog, download links and screenshot. Build the wheel and source archive, inspect their contents and test each one in a clean environment. Compile a generated C header.
2. Push the commit, run **Portable release** manually and check all five native builds. Manual runs only produce workflow artifacts. Check the desktop launch on available systems.
3. Tag the tested commit with `vX.Y.Z` and push the tag. The workflow validates the tag, reruns CI, rebuilds the five downloads and creates a draft only after all checks pass.
4. The publication job downloads the draft, compares the SHA-256 manifest and verifies each asset before marking the release as latest. Check the public links and the downloaded checksums again. Investigate a failed draft before retrying. Keep the Python packages as development artifacts.
