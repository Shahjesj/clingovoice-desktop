"""Headless GUI smoke test.

Creates the real CustomTkinter window under a virtual display
(xvfb-run) and checks the widgets exist. Skips cleanly when no
display is available.
"""

import pytest

tk = pytest.importorskip("tkinter")


def test_gui_builds_without_blocking():
    from clingovoice.gui import App

    try:
        app = App()
    except tk.TclError as exc:
        pytest.skip(f"no display available: {exc}")
    try:
        assert app.title().startswith("ClingoVoice")
        assert app.voice_combo.cget("values"), "voice dropdown is empty"
        assert app.lang_combo.cget("values"), "language dropdown is empty"
        # Word/char counter updates.
        app.text.delete("1.0", "end")
        app.text.insert("1.0", "Hello world test")
        app._on_text_change()
        assert app.count_var.get().startswith("3 words")
        # Language change filters the voice list.
        app.lang_var.set("hi — Hindi")
        app._on_lang_change()
        assert all("Hindi" in v for v in app.voice_combo.cget("values"))
        # New design: teal Generate button, sidebar sliders, history rows.
        assert app.btn_gen.cget("fg_color") == "#14B8A6"
        assert app.history_box is not None
        # Voice preview button is present next to the voice dropdown.
        assert app.btn_preview is not None
        assert "Preview voice" in app.btn_preview.cget("text")
        assert app._preview_playing is False
    finally:
        app.destroy()
