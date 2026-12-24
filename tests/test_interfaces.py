import asyncio

from textual.widgets import Input, Select

from ntc_lut.cli import main
from ntc_lut.tui.app import GeneratorApp


def test_cli_output(capsys, tmp_path):
    args = "--beta-pair 50 3380 --beta-pair 85 3434 --format csv --verbose".split()
    assert main(["generate", *args]) == 0
    out, err = capsys.readouterr()
    assert out.startswith("temp_C,counts\n-10,1556\n") and len(out.splitlines()) == 21
    assert "RMS" in err and "Extrapolation" in err
    path = tmp_path / "table.csv"
    assert main(["generate", *args, "-o", str(path)]) == 0
    assert main(["generate", *args, "-o", str(path)]) == 1
    assert path.read_text() == out
    assert main(["generate", *args, "-o", str(tmp_path)]) == 1
    assert "directory" in capsys.readouterr().err


def test_tui_export(tmp_path, monkeypatch):
    documents = tmp_path / "Mis documentos"
    monkeypatch.setattr("ntc_lut.tui.widgets.user_documents_path", lambda: documents)

    async def exercise():
        app = GeneratorApp()
        path = tmp_path / "lut.csv"
        path.write_text("original")
        async with app.run_test(size=(110, 42)) as pilot:
            workspace = app.screen
            await pilot.pause()
            await app.workers.wait_for_complete()
            app.query_one("#bits", Input).value = "17"
            await pilot.pause()
            assert app.table is None
            await pilot.press("f2")
            await app.workers.wait_for_complete()
            assert app.table.counts[7] == 65536
            await pilot.resize_terminal(80, 24)
            await pilot.press("f3")
            field = app.screen.query_one("#path", Input)
            kind = app.screen.query_one("#format", Select)
            assert field.value == str(documents / "thermistor.h")
            kind.value = "python"
            await pilot.pause()
            assert field.value == str(documents / "thermistor.py")
            assert not documents.exists()
            await pilot.click("#save")
            await app.workers.wait_for_complete()
            await pilot.pause()
            assert app.screen is workspace
            assert (documents / "thermistor.py").is_file()

            await pilot.press("f3")
            field = app.screen.query_one("#path", Input)
            kind = app.screen.query_one("#format", Select)
            field.value = str(tmp_path / "thermistor.h")
            kind.value = "python"
            await pilot.pause()
            assert field.value == str(tmp_path / "thermistor.py")
            field.value = str(path)
            kind.value = "csv"
            await pilot.pause()
            assert field.value == str(path)
            await pilot.click("#save")
            await app.workers.wait_for_complete()
            await pilot.pause()
            assert path.read_text() == "original"
            assert not app.screen.query_one(".dialog").disabled
            await pilot.pause(0.4)
            await pilot.click("#save")
            await app.workers.wait_for_complete()
            await pilot.pause()
            assert app.screen is workspace
            assert "25,65536" in path.read_text()
    asyncio.run(exercise())
