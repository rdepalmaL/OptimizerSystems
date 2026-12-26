# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['OptimizerSystems.py'],
    pathex=[],
    binaries=[],
    datas=[('Imagens', 'Imagens'), ('ArquivosOtimizacao/EmptyStandbyList.exe', 'ArquivosOtimizacao')],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)

# Tkinter does not need Tcl's timezone database for this app. On the current
# Python/PyInstaller combination, bundling these files in one-file mode causes
# bootloader extraction failures before the app starts.
a.datas = [
    item
    for item in a.datas
    if not item[0].replace('/', '\\').startswith('_tcl_data\\tzdata\\')
]

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    name='OptimizerSystems',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    icon='Imagens\\app_icon.ico',
    upx_exclude=[],
    exclude_binaries=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    # The application manages protected Windows resources and must start
    # elevated so all maintenance actions have the required permissions.
    uac_admin=True,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='OptimizerSystems',
)
