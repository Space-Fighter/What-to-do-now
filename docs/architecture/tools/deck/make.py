"""Writes the Claude deck's files. python make.py <output folder>"""
import importlib
import os
import sys

import core

for f in sorted(os.listdir(core.HERE)):
    if f.startswith("ch") and f.endswith(".py") and f != "check.py":
        importlib.import_module(f[:-3])
sys.modules["ch1_start"].contents()
changed = core.write(sys.argv[1])
print(len(core.SLIDES), "slides;", len(changed), "files changed")
print(*core.WARN, sep="\n")
