# -*- coding: utf-8 -*-
from PyInstaller.archive.readers import CArchiveReader
import pathlib
archive = CArchiveReader('build/ShipGame/ShipGame.pkg')
print(len(archive.toc))
for name in archive.toc.keys():
    if name.endswith('PYZ.pyz'):
        payload = archive.extract(name)
        pathlib.Path('extracted_PYZ.pyz').write_bytes(payload)
        print('extracted to extracted_PYZ.pyz')
        break
else:
    print('PYZ not found')
