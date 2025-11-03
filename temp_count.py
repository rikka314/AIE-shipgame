# -*- coding: utf-8 -*-
import pathlib
text = pathlib.Path("src/ui/app.py").read_text(encoding="utf-8")
print("triple", text.count('"""'))
