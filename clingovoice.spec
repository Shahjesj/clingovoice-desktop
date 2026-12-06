# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec for ClingoVoice.
# Run: ./build_exe.sh   (or: pyinstaller clingovoice.spec)
# The Kokoro model is downloaded at first run, NOT bundled.
# The 15 pre-installed voice previews ARE bundled (clingovoice/previews/).

block_cipher = None

a = Analysis(
    ["run_gui.py"],
    pathex=[],
    binaries=[],
    datas=[("clingovoice/previews", "clingovoice/previews")],
    hiddenimports=["kokoro_onnx", "onnxruntime", "soundfile", "espeakng_loader"],
    hookspath=[],
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="ClingoVoice",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="ClingoVoice",
)
