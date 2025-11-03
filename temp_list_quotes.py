# -*- coding: utf-8 -*-
import pathlib
lines = pathlib.Path("src/ui/app.py").read_text(encoding="utf-8").splitlines()
for idx,line in enumerate(lines,1):
    if '"""' in line:
        print(idx, line)
