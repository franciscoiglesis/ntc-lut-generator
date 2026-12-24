"""Terminal entry point and batch generation."""

import argparse
from decimal import Decimal, InvalidOperation
from pathlib import Path
import sys

from . import __version__
from .exporters import diagnostics, format_table, save
from .generator import generate
from .models import BetaPairs, Calibration, Coefficients, Settings, SingleBeta


class Parser(argparse.ArgumentParser):
    def _parse_optional(self, arg_string: str):
        # Accept negative scientific coefficients such as -1.2e-8.
        if arg_string.startswith("-"):
            try:
                float(arg_string)
            except ValueError:
                pass
            else:
                return None
        return super()._parse_optional(arg_string)


def parser() -> Parser:
    root = Parser(prog="ntc-lut", description="Generate NTC thermistor ADC tables. Run without arguments for the TUI.")
    root.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    command = root.add_subparsers(dest="command").add_parser(
        "generate", help="Generate a table without the TUI.", allow_abbrev=False,
    )
    model = command.add_mutually_exclusive_group(required=True)
    model.add_argument("--beta", type=float, metavar="K", help="Single beta in kelvin.")
    model.add_argument("--beta-pair", action="append", nargs=2, type=float, metavar=("TEMP_C", "BETA_K"),
                       help="Repeat with at least two distinct temperatures other than 25 °C.")
    model.add_argument("--point", action="append", nargs=2, type=float, metavar=("TEMP_C", "OHMS"),
                       help="Repeat for three or more calibration points.")
    model.add_argument("--coefficients", nargs=3, type=float, metavar=("A", "B", "C"),
                       help="Steinhart–Hart coefficients for resistance in ohms.")
    command.add_argument("--r25", type=float, help="Resistance at 25 °C in ohms for beta models (default 10000).")
    command.add_argument("--fixed-resistor", type=float, default=10000, metavar="OHMS",
                         help="Divider resistor. Default %(default)s.")
    command.add_argument("--adc-bits", type=int, default=13, help="ADC resolution, 1 to 32 bits. Default %(default)s.")
    command.add_argument("--orientation", choices=["top", "bottom"], default="top",
                         help="NTC connected to Vref (top) or ground (bottom). Default %(default)s.")
    command.add_argument("--rounding", choices=["nearest", "floor", "ceil"], default="nearest",
                         help="Nearest rounds half counts upward. Default %(default)s.")
    command.add_argument("--start-c", default="-10", help="Lower temperature bound in °C. Default %(default)s.")
    command.add_argument("--stop-c", default="85", help="Upper temperature bound in °C. Default %(default)s.")
    command.add_argument("--step-c", default="5", help="Positive temperature increment in °C. Default %(default)s.")
    command.add_argument("--order", choices=["ascending", "descending"], default="ascending",
                         help="Temperature order. Default %(default)s.")
    command.add_argument("--format", choices=["c", "csv", "python"], default="c",
                         help="Output format. Default %(default)s.")
    command.add_argument("--name", default="ntc_lut", help="C array or Python list name. Default %(default)s.")
    command.add_argument("--progmem", action="store_true", help="Use AVR flash storage in C.")
    command.add_argument("--output", "-o", type=Path, help="Write to a file instead of stdout.")
    command.add_argument("--force", action="store_true", help="Replace an existing output file.")
    command.add_argument("--verbose", action="store_true", help="Show fit diagnostics on stderr.")
    return root


def main(argv: list[str] | None = None) -> int:
    root = parser()
    args = root.parse_args(argv)
    if not args.command:
        if sys.stdin.isatty() and sys.stdout.isatty():
            from .tui.app import GeneratorApp
            GeneratorApp().run()
        else:
            root.print_help()
        return 0
    try:
        r25 = 10000 if args.r25 is None else args.r25
        if args.beta is not None:
            model = SingleBeta(r25, args.beta)
        elif args.beta_pair:
            model = BetaPairs(r25, tuple(map(tuple, args.beta_pair)))
        elif args.r25 is not None:
            raise ValueError("--r25 only applies to beta models.")
        elif args.point:
            model = Calibration(tuple(map(tuple, args.point)))
        else:
            model = Coefficients(*args.coefficients)
        settings = Settings(args.fixed_resistor, args.adc_bits, args.orientation, args.rounding,
                            Decimal(args.start_c), Decimal(args.stop_c), Decimal(args.step_c), args.order)
        table = generate(model, settings)
        content = format_table(table, args.format, args.name, args.progmem)
        if args.verbose:
            print(diagnostics(table), file=sys.stderr)
        for warning in table.warnings:
            print(f"Warning: {warning}", file=sys.stderr)
        if args.output:
            save(args.output, content, args.force)
        else:
            sys.stdout.write(content)
    except (ValueError, InvalidOperation) as exc:
        root.error("Invalid decimal temperature or step." if isinstance(exc, InvalidOperation) else str(exc))
    except OSError as exc:
        print(f"ntc-lut: {exc}", file=sys.stderr)
        return 1
    return 0
