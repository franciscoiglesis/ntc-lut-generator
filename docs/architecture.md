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

## Release checks

Build the wheel and source archive from a clean checkout. Install each
in a fresh environment and verify the CLI, terminal styles and exports.
Compile an example header, check the license and review archive contents.
Tag the commit that passed CI. Publish both packages and their SHA-256
checksums on GitHub Releases, then verify the downloaded artifacts.
