"""Interactive workbench with a bounded preview and background generation."""

import asyncio

from textual import on, work
from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.events import Resize
from textual.widgets import Button, DataTable, Footer, Input, Label, Select, Static

from .. import __version__
from ..exporters import diagnostics
from ..generator import generate
from ..models import Sensitivity, Table
from .widgets import Configuration, Export, Help


def format_adc(table: Table) -> str:
    def sensitivity(value: Sensitivity | None) -> str:
        if value is None:
            return "N/A"
        i = value.interval
        start, end = table.temperature(i), table.temperature(i + 1)
        return f"{value.counts_per_c:.2f} counts/°C   {start:f} → {end:f} °C"

    adc = table.adc
    return (
        f"ADC range         {adc.low} – {adc.high}\n"
        f"Span              {adc.high - adc.low} counts\n"
        f"ADC utilization   {adc.utilization:.2f} %\n"
        f"Min sensitivity   {sensitivity(adc.minimum)}\n"
        f"Max sensitivity   {sensitivity(adc.maximum)}"
    )


class GeneratorApp(App):
    TITLE = "NTC LUT Generator"
    CSS_PATH = "styles.tcss"
    BINDINGS = [
        ("f1", "help", "Help"), ("f2", "generate", "Generate"),
        ("f3", "export", "Export"), ("f4", "reset", "Reset"),
        ("f5", "panel", "Panels"), ("ctrl+q", "quit", "Quit"),
    ]
    table: Table | None = None
    revision = 0
    preview = False

    def compose(self) -> ComposeResult:
        with Horizontal(id="mast"):
            yield Static(" ◈  NTC LUT Generator", id="brand")
            yield Static(f"v{__version__}  ", id="version")
        with Horizontal(id="workspace"):
            with Vertical(id="editor"):
                yield Configuration()
                with Horizontal(classes="buttons"):
                    yield Button("Generate  F2", id="generate", variant="primary", compact=True)
                    yield Button("Export  F3", id="export", disabled=True, compact=True)
            with VerticalScroll(id="results"):
                yield Label("LOOKUP TABLE", id="heading", classes="section")
                yield DataTable(id="grid", zebra_stripes=True, cursor_type="row")
                yield Static(id="summary")
                yield Label("ADC DIAGNOSTICS", classes="section")
                yield Static(id="adc")
                yield Static(id="repeats")
                yield Label("STEINHART–HART FIT", id="fit-heading", classes="section")
                yield Static(id="metrics")
        yield Static("F2  Generate a table to preview the response.", id="status", markup=False)
        yield Footer()

    def on_mount(self) -> None:
        self.query_one(DataTable).add_columns("Temp °C", "Resistance Ω", "ADC counts")
        self.layout_panels()
        self.call_after_refresh(self.action_generate, False)

    def on_resize(self, event: Resize) -> None:
        if self.is_mounted:
            self.layout_panels()

    def layout_panels(self) -> None:
        narrow = self.size.width < 88
        self.query_one("#editor").display = not narrow or not self.preview
        self.query_one("#results").display = not narrow or self.preview
        self.query_one("#editor").set_class(narrow, "wide")
        self.query_one("#results").set_class(self.size.height < 35, "compact")
        self.query_one(DataTable).cell_padding = 3 if self.size.width >= 100 else 1

    def action_panel(self) -> None:
        self.preview = not self.preview
        self.layout_panels()
        if self.preview:
            self.query_one(DataTable).focus()
        else:
            self.query_one("#model").focus()

    def status(self, message: str, error: bool = False) -> None:
        bar = self.query_one("#status", Static)
        bar.set_class(error, "error")
        bar.update(message)

    @on(Input.Changed, "Configuration Input")
    def edited(self, event: Input.Changed) -> None:
        event.input.remove_class("invalid")
        self.invalidate()

    @on(Select.Changed, "Configuration Select")
    @on(Button.Pressed, "#add")
    @on(Button.Pressed, ".remove")
    def invalidate(self) -> None:
        self.revision += 1
        self.table = None
        self.query_one("#export").disabled = True
        self.query_one("#results").add_class("stale")
        self.status("Settings changed. Press F2 to refresh the preview.")

    @on(Button.Pressed, "#generate")
    def generate_clicked(self) -> None:
        self.action_generate()

    @work(exclusive=True)
    async def action_generate(self, show_preview: bool = True) -> None:
        self.invalidate()
        revision = self.revision
        self.status("Generating…")
        try:
            model, settings = self.query_one(Configuration).read()
            table = await asyncio.to_thread(generate, model, settings)
        except ValueError as exc:
            if revision == self.revision:
                self.status(str(exc), True)
            return
        if revision != self.revision:
            return
        self.table = table
        self.query_one("#results").remove_class("stale")
        self.query_one("#export").disabled = False
        grid = self.query_one(DataTable)
        grid.clear()
        size = len(table.counts)
        limit = min(size, 500)
        heading = "LOOKUP TABLE" + ("   ·   FIRST 500 ROWS" if size > limit else "")
        self.query_one("#heading", Label).update(heading)
        grid.add_rows((f"{table.temperature(i):>7f}", f"{table.resistance[i]:>12,.6g}", f"{table.counts[i]:>10}")
                      for i in range(limit))
        summary, _, detail = diagnostics(table).partition("\n")
        self.query_one("#summary", Static).update(summary)
        self.query_one("#metrics", Static).update(detail)
        self.query_one("#fit-heading").display = bool(detail)
        self.query_one("#metrics").display = bool(detail)
        self.query_one("#adc", Static).update(format_adc(table))
        repeats = self.query_one("#repeats", Static)
        repeats.update(f"Repeated counts   {table.adc.repeats} / {size - 1} intervals")
        repeats.set_class(table.adc.repeats > 0, "warning")
        self.status("  ".join(table.warnings) or "Ready. Press F3 to export.")
        if self.size.width < 88 and not self.preview and show_preview:
            self.action_panel()

    @on(Button.Pressed, "#export")
    def action_export(self) -> None:
        if self.table is not None:
            self.push_screen(Export(self.table))
        else:
            self.status("Press F2 to generate before exporting.", True)

    def action_help(self) -> None:
        self.push_screen(Help())

    async def action_reset(self) -> None:
        self.invalidate()
        self.preview = False
        self.layout_panels()
        await self.query_one(Configuration).remove()
        await self.query_one("#editor").mount(Configuration(), before=0)
        self.call_after_refresh(self.action_generate, False)
