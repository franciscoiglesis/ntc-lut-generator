"""Configuration controls and modal dialogs."""

import asyncio
from decimal import Decimal, InvalidOperation
from pathlib import Path

from platformdirs import user_documents_path
from textual import on, work
from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Button, Checkbox, Input, Label, Select, Static

from ..exporters import format_table, save
from ..models import BetaPairs, Calibration, Coefficients, Model, Settings, SingleBeta, Table


def choice(key: str, values: dict[str, str]) -> Select:
    return Select([(v, k) for k, v in values.items()], allow_blank=False,
                  value=next(iter(values)), id=key, compact=True)


def field(title: str, control: Input | Select) -> Horizontal:
    return Horizontal(Label(title), control, classes="field")


class Point(Horizontal):
    def __init__(self, temperature: str = "", value: str = "") -> None:
        super().__init__(Input(temperature, placeholder="°C", compact=True),
                         Input(value, placeholder="Value", compact=True),
                         Button("×", compact=True, classes="remove", tooltip="Remove point"))


class Configuration(VerticalScroll):
    def compose(self) -> ComposeResult:
        yield Label("01   THERMISTOR", classes="section")
        yield choice("model", {"pairs": "Multiple beta", "single": "Single beta",
                               "sh": "Steinhart–Hart", "points": "Calibration points"})
        with VerticalScroll(id="nominal", classes="group"):
            yield field("R25  Ω", Input("10000", id="r25", compact=True))
        with VerticalScroll(id="single", classes="group"):
            yield field("Beta  K", Input("3950", id="beta", compact=True))
        with VerticalScroll(id="sh", classes="group"):
            for key, value in zip("abc", ("0.00086883", "0.00025472", "1.78064e-7")):
                yield field(key.upper(), Input(value, id=key, compact=True))
        with VerticalScroll(id="pairs", classes="group"):
            yield Label("Temperature °C     Beta K", classes="hint")
            yield Point("50", "3380")
            yield Point("85", "3434")
        with VerticalScroll(id="points", classes="group"):
            yield Label("Temperature °C     Resistance Ω", classes="hint")
            for temp, r in (("0", "33620"), ("25", "10000"), ("50", "3588")):
                yield Point(temp, r)
        yield Button("+ Add point", id="add", compact=True)
        yield Label("02   VOLTAGE DIVIDER", classes="section")
        yield field("Fixed R  Ω", Input("10000", id="fixed", compact=True))
        yield field("ADC bits", Input("13", id="bits", compact=True))
        yield field("NTC position", choice("orientation", {"top": "Top · Vref", "bottom": "Bottom · GND"}))
        yield field("Rounding", choice("rounding", {"nearest": "Nearest", "floor": "Floor", "ceil": "Ceil"}))
        yield Label("03   TEMPERATURE", classes="section")
        yield Label("Start °C      Stop °C       Step °C", classes="hint")
        with Horizontal(classes="range"):
            for key, value in (("start", "-10"), ("stop", "85"), ("step", "5")):
                yield Input(value, id=key, compact=True)
        yield field("Order", choice("order", {"ascending": "Ascending", "descending": "Descending"}))

    def on_mount(self) -> None:
        self.switch()

    def selected(self, key: str) -> str:
        return str(self.query_one("#" + key, Select).value)

    @on(Select.Changed, "#model")
    def switch(self) -> None:
        model = self.selected("model")
        for key in ("pairs", "single", "sh", "points"):
            self.query_one("#" + key).display = key == model
        self.query_one("#nominal").display = model in ("single", "pairs")
        self.query_one("#add").display = model in ("points", "pairs")

    @on(Button.Pressed, "#add")
    async def add_point(self) -> None:
        point = Point()
        await self.query_one("#" + self.selected("model")).mount(point)
        point.query_one(Input).focus()

    @on(Button.Pressed, ".remove")
    async def remove_point(self, event: Button.Pressed) -> None:
        await event.button.parent.remove()

    def read(self) -> tuple[Model, Settings]:
        def number(control: Input, kind: type = float):
            try:
                value = kind(control.value)
                if not Decimal(control.value).is_finite():
                    raise ValueError
                return value
            except (ValueError, InvalidOperation):
                control.add_class("invalid")
                control.focus()
                raise ValueError("Enter a finite number in the highlighted field.") from None

        def get(key: str, kind: type = float):
            return number(self.query_one("#" + key, Input), kind)

        mode = self.selected("model")
        if mode == "single":
            model = SingleBeta(get("r25"), get("beta"))
        elif mode == "sh":
            model = Coefficients(get("a"), get("b"), get("c"))
        else:
            points = tuple(tuple(number(control) for control in row.query(Input))
                           for row in self.query(f"#{mode} Point"))
            model = BetaPairs(get("r25"), points) if mode == "pairs" else Calibration(points)
        settings = Settings(get("fixed"), get("bits", int), self.selected("orientation"),
                            self.selected("rounding"), get("start", Decimal), get("stop", Decimal),
                            get("step", Decimal), self.selected("order"))
        return model, settings


class Help(ModalScreen):
    BINDINGS = [("escape", "dismiss", "Close")]

    def compose(self) -> ComposeResult:
        with VerticalScroll(classes="dialog"):
            yield Label("QUICK GUIDE", classes="section")
            yield Static(
                "Choose a model and enter resistance in ohms.\n\n"
                "Multiple beta · Enter at least two B(25/T) pairs. Omit 25 °C.\n"
                "Single beta · Enter R25 and beta in kelvin.\n"
                "Steinhart–Hart · Enter A, B, C for ln(R in ohms).\n"
                "Calibration · Enter at least three distinct °C and Ω pairs.\n\n"
                "Top connects the NTC to Vref. Bottom connects it to ground. "
                "Use a positive step in either order.\n\n"
                "Tab moves focus. F2 generates. F3 exports. F4 resets. "
                "F5 switches panels on narrow screens.")
            yield Button("Close   Esc", id="close-help", compact=True)

    @on(Button.Pressed)
    def close_help(self) -> None:
        self.dismiss()


class Export(ModalScreen):
    BINDINGS = [("escape", "cancel", "Cancel")]
    filenames = {"c": "thermistor.h", "csv": "thermistor.csv", "python": "thermistor.py"}

    def __init__(self, table: Table) -> None:
        super().__init__()
        self.table = table
        self.documents = user_documents_path()
        self.previous_format = "c"
        self.confirm = False
        self.busy = False

    def compose(self) -> ComposeResult:
        with VerticalScroll(classes="dialog"):
            yield Label("EXPORT TABLE", classes="section")
            yield field("Format", choice("format", {"c": "C header", "csv": "CSV", "python": "Python"}))
            yield field("Name", Input("ntc_lut", id="name", compact=True))
            yield Checkbox("AVR PROGMEM", id="progmem", compact=True)
            yield field("Save as", Input(str(self.documents / self.filenames["c"]), id="path", compact=True))
            yield Label("PREVIEW  ·  FIRST 10 ROWS", classes="section")
            yield Static(id="sample", markup=False)
            with Vertical(id="export-actions"):
                yield Static(id="feedback", markup=False)
                with Horizontal(classes="buttons"):
                    yield Button("Save", id="save", variant="primary", compact=True)
                    yield Button("Cancel", id="cancel", compact=True)

    def options(self) -> tuple[str, str, bool]:
        kind = str(self.query_one("#format", Select).value)
        return kind, self.query_one("#name", Input).value, kind == "c" and self.query_one(Checkbox).value

    @on(Select.Changed)
    @on(Input.Changed)
    @on(Checkbox.Changed)
    def refresh_preview(self) -> None:
        kind, name, progmem = self.options()
        path = self.query_one("#path", Input)
        if kind != self.previous_format:
            current = Path(path.value)
            if current.name == self.filenames[self.previous_format]:
                path.value = str(current.with_name(self.filenames[kind]))
            self.previous_format = kind
        self.query_one("#name").disabled = kind == "csv"
        self.query_one(Checkbox).display = kind == "c"
        self.confirm = False
        self.query_one("#save", Button).label = "Save"
        self.query_one("#feedback", Static).update("")
        try:
            sample = format_table(self.table, kind, name, progmem, limit=10)
        except ValueError as exc:
            sample = str(exc)
        self.query_one("#sample", Static).update(sample)

    @on(Button.Pressed, "#cancel")
    def action_cancel(self) -> None:
        if not self.busy:
            self.dismiss()

    @on(Button.Pressed, "#save")
    @work
    async def write_table(self) -> None:
        if self.busy:
            return
        destination = self.query_one("#path", Input).value
        if not destination.strip():
            self.query_one("#feedback", Static).update("Enter a file name.")
            return
        path = Path(destination)
        options = self.options()
        self.busy = True
        dialog = self.query_one(".dialog")
        dialog.disabled = True
        try:
            text = await asyncio.to_thread(format_table, self.table, *options)
            if path.expanduser().parent == self.documents and not self.documents.exists():
                await asyncio.to_thread(self.documents.mkdir, parents=True, exist_ok=True)
            await asyncio.to_thread(save, path, text, self.confirm)
        except FileExistsError:
            self.confirm = True
            self.query_one("#feedback", Static).update("File exists. Confirm replacement below.")
            self.query_one("#save", Button).label = "Replace"
        except (OSError, ValueError, RuntimeError) as exc:
            self.query_one("#feedback", Static).update(str(exc))
        else:
            self.app.notify(f"Saved {path}")
            self.dismiss()
            return
        finally:
            self.busy = False
        # Only a failed save leaves the dialog open for a retry.
        dialog.disabled = False
