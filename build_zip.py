#!/usr/bin/env python3
import os, zipfile
SRC = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.expanduser("~/workspace/your_files/linux-wizard/Linux-Wizard.zip")
FILES = [
    ("linux_wizard.py", 0o100644),
    ("install.sh", 0o100755),
    ("Install-Linux-Wizard.desktop", 0o100755),
    ("README.md", 0o100644),
]
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
    for name, mode in FILES:
        info = zipfile.ZipInfo(name)
        info.external_attr = mode << 16
        info.compress_type = zipfile.ZIP_DEFLATED
        with open(os.path.join(SRC, name), "rb") as f:
            z.writestr(info, f.read())
print(OUT)
with zipfile.ZipFile(OUT) as z:
    for i in z.infolist():
        print(i.filename, oct(i.external_attr >> 16), i.file_size)
