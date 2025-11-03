# -*- coding: utf-8 -*-
from PyInstaller.archive.readers import ZlibArchiveReader
arch = ZlibArchiveReader('build/ShipGame/PYZ-00.pyz')
for name in arch.toc.keys():
    if 'app' in name:
        print(name)
