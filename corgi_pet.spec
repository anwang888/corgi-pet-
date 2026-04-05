# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec for Corgi Desktop Pet
# Usage: pyinstaller corgi_pet.spec

import sys
import os

block_cipher = None

# Resource files (OS-specific separator)
sep = ';' if sys.platform == 'win32' else ':'
datas = [
    ('corgi.png', '.'),
    ('words.json', '.'),
]

a = Analysis(
    ['corgi_pet.py'],
    pathex=[],
    binaries=[],
    datas=datas,
    hiddenimports=[
        'gi',
        'gi.repository.Gtk',
        'gi.repository.Gdk',
        'gi.repository.GLib',
        'gi.repository.Pango',
        'gi.repository.PangoCairo',
        'cairo',
        'PIL',
        'PIL.Image',
        'PIL.ImageDraw',
        'PIL.ImageFilter',
    ],
    hookspath=[],
    hooksconfig={},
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
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='corgi_pet',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,  # No console window
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,  # Add .ico file here if available
)
