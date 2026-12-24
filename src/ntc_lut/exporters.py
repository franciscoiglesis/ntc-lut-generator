"""Plain text exports and atomic file output."""

import keyword
import os
from pathlib import Path
import re
from tempfile import NamedTemporaryFile

from .models import Table

C_RESERVED = set("""
auto break case char const continue default do double else enum extern float for goto
if inline int long register restrict return short signed sizeof static struct switch
typedef union unsigned void volatile while alignas alignof bool constexpr false nullptr
static_assert thread_local true typeof typeof_unqual PROGMEM main
and and_eq asm bitand bitor catch char8_t char16_t char32_t class compl concept
consteval constinit const_cast co_await co_return co_yield decltype delete dynamic_cast
explicit export friend mutable namespace new noexcept not not_eq operator or or_eq
private protected public reinterpret_cast requires static_cast template this throw
try typeid typename using virtual wchar_t xor xor_eq
""".split())
STDINT_SYMBOL = re.compile(
    r"u?int(?:(?:_fast|_least)?[0-9]+|max|ptr)_t"
    r"|(?:U?INT(?:(?:_FAST|_LEAST)?[0-9]+|MAX|PTR)|SIZE|PTRDIFF|SIG_ATOMIC|WCHAR|WINT)_(?:MIN|MAX|WIDTH|C)"
)


def format_table(table: Table, kind: str, name: str = "ntc_lut", progmem: bool = False,
                 limit: int | None = None) -> str:
    if progmem and kind != "c":
        raise ValueError("PROGMEM is only available for C.")
    counts = table.counts[:limit]
    if kind == "csv":
        return "temp_C,counts\n" + "".join(
            f"{table.temperature(i):f},{v}\n" for i, v in enumerate(counts)
        )
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", name):
        raise ValueError("Use a name starting with a letter, then letters, digits or underscores.")
    start, step = table.temperature(0), table.step
    rows = [", ".join(map(str, counts[i:i+10])) for i in range(0, len(counts), 10)]
    body = ",\n    ".join(rows)
    if kind == "python":
        if keyword.iskeyword(name):
            raise ValueError("Choose a name other than a Python keyword.")
        return (f"{name}_start_c = {start:f}\n{name}_step_c = {step:f}\n"
                f"{name} = [\n    {body}\n]\n")
    if kind != "c" or name in C_RESERVED or STDINT_SYMBOL.fullmatch(name):
        raise ValueError("Choose a name other than a C/C++ keyword or reserved symbol.")
    width = next(n for n in (8, 16, 32) if table.settings.bits <= n)
    guard = f"NTC_LUT_{name}_H"
    include = "#include <avr/pgmspace.h>\n" if progmem else ""
    storage = " PROGMEM" if progmem else ""
    return (f"#ifndef {guard}\n#define {guard}\n#include <stdint.h>\n{include}\n"
            f"static const double {name}_start_c = {start:f};\n"
            f"static const double {name}_step_c = {step:f};\n"
            f"static const uint{width}_t {name}[]{storage} = {{\n    {body}\n}};\n"
            f"#endif /* {guard} */\n")


def save(path: Path, content: str, overwrite: bool = False) -> None:
    try:
        path = path.expanduser()
    except RuntimeError as exc:
        raise OSError(f"Cannot expand output path {path}") from exc
    if path.is_dir():
        raise IsADirectoryError(f"Choose a file, not a directory: {path}")
    stream = NamedTemporaryFile(mode="w", dir=path.parent, encoding="utf-8",
                                newline="\n", delete=False)
    temp = Path(stream.name)
    try:
        with stream:
            stream.write(content)
        if overwrite:
            os.replace(temp, path)
        elif os.name == "nt":
            # On Windows rename is atomic and refuses an existing target.
            os.rename(temp, path)
        else:
            os.link(temp, path)
    except FileExistsError as exc:
        raise FileExistsError(f"File already exists: {path}") from exc
    finally:
        temp.unlink(missing_ok=True)


def diagnostics(table: Table) -> str:
    lines = [f"{len(table.counts):,} rows · {table.settings.bits}-bit ADC"]
    if table.fit:
        fit = table.fit
        sh = fit.coefficients
        lines.extend([f"A={sh.A:.12g}  B={sh.B:.12g}  C={sh.C:.12g}",
                      f"RMS {fit.rms_c:.4g} °C · Max {fit.max_c:.4g} °C · "
                      f"Range {fit.low_c:g} to {fit.high_c:g} °C"])
    return "\n".join(lines)
