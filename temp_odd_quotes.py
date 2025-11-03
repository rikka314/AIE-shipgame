# -*- coding: utf-8 -*-
import pathlib
lines = pathlib.Path("src/ui/app.py").read_text(encoding="utf-8").splitlines()
odd = [idx for idx,line in enumerate(lines,1) if line.count('"') % 2 == 1]
print(len(odd))
for idx in odd:
    print(idx, lines[idx-1])
