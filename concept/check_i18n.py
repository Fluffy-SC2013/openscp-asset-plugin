"""Run with desktop Python and Tk. Never touch a user's settings or snapshots."""
import ast
import re
import tempfile
from pathlib import Path
from unittest.mock import patch

import studio_i18n as i18n
import studio_ui as ui


def check():
    source = Path(ui.__file__).read_text(encoding="utf8")
    messages = {node.value for node in ast.walk(ast.parse(source))
                if isinstance(node, ast.Constant) and isinstance(node.value, str)
                and re.search("[一-龥]", node.value)}
    assert messages == i18n.EN.keys(), messages.symmetric_difference(i18n.EN)
    for key, value in i18n.EN.items():
        assert value and key.count("{}") == value.count("{}"), key

    with tempfile.TemporaryDirectory() as temp, patch.object(ui, "OUT", Path(temp)), \
            patch.object(i18n, "preference_path", return_value=Path(temp)/"language.txt"):
        app = ui.Studio()
        app.withdraw()
        try:
            for name in ("studio.json", "studio_custom.json", "state17.json"):
                app.configure_recipe(ui.load(ui.ROOT/name))
                app.brief.insert("end", "保留 input")
                app.fields["rotation"].set("12.5")
                before = app.values()
                app.fields["rotation"].set("-")
                for code in ("en", "zh-CN"):
                    app.languages.set(i18n.LANGUAGES[code])
                    app.switch_language()
                    assert app.language == i18n.language() == code
                    assert ("Blockout" in app.title()) == (code == "en")
                    assert app.fields["rotation"].get() == "-"
                    assert ("Total height" in app.labels["pitch"].cget("text")) == (
                        code == "en" and before["shape"] == "quarter")
                    for dialog in (app.auto_size, app.scales):
                        dialog()
                        app.grab_current().destroy()
                app.fields["rotation"].set("12.5")
                assert app.values() == before
        finally:
            app.destroy()
    print("Bilingual Studio OK")


if __name__ == "__main__":
    check()
