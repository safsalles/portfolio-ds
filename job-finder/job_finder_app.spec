# -*- mode: python ; coding: utf-8 -*-
# Rode com: python -m PyInstaller job_finder_app.spec (de dentro de job-finder\)
from PyInstaller.utils.hooks import collect_all

playwright_datas, playwright_bins, playwright_hidden = collect_all("playwright")

a = Analysis(
    ["app/main.py"],
    pathex=["."],
    binaries=playwright_bins,
    datas=[("app/web", "app/web")] + playwright_datas,
    hiddenimports=playwright_hidden,
    excludes=["pytest", "tkinter"],
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="JobFinder", console=True)
coll = COLLECT(exe, a.binaries, a.datas, name="JobFinder")
