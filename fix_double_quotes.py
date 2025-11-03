# -*- coding: utf-8 -*-
import pathlib
path = pathlib.Path("src/ui/app.py")
text = path.read_text(encoding="utf-8")
text = text.replace('"", "info"', '", "info"')
text = text.replace('"", "warning"', '", "warning"')
text = text.replace('"", "error"', '", "error"')
text = text.replace('""', '"')
path.write_text(text, encoding="utf-8")
