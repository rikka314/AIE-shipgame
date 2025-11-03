# -*- coding: utf-8 -*-
from PyInstaller.archive.readers import ZlibArchiveReader
arch = ZlibArchiveReader('extracted_PYZ.pyz')
for name in arch.toc.keys():
    print(name)
