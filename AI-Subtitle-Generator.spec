# -*- mode: python ; coding: utf-8 -*-
import os
from pathlib import Path
from PyInstaller.utils.hooks import collect_all

datas = [
    ('README.md', '.'),
    ('LICENSE', '.'),
    ('assets/app.ico', 'assets'),
    ('vendor/ffmpeg/LICENSE', 'vendor/ffmpeg'),
    ('vendor/ffmpeg/README.md', 'vendor/ffmpeg'),
]
binaries = []
hiddenimports = ['whisper', 'tkinterdnd2', 'torch', 'numpy', 'tiktoken']
ffmpeg_path = Path('vendor/ffmpeg/bin/ffmpeg.exe')
if not ffmpeg_path.is_file():
    raise FileNotFoundError(
        'Release builds require vendor/ffmpeg/bin/ffmpeg.exe. '
        'See vendor/ffmpeg/README.md.'
    )
binaries.append((str(ffmpeg_path), 'vendor/ffmpeg/bin'))
tmp_ret = collect_all('whisper')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]
tmp_ret = collect_all('torch')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]
tmp_ret = collect_all('tkinterdnd2')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]


a = Analysis(
    ['app.py'],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

# The Microsoft Store package needs unpacked files; store/build_msix.ps1 sets this.
one_folder = os.environ.get('AI_SUBTITLE_GENERATOR_ONEDIR') == '1'

exe = EXE(
    pyz,
    a.scripts,
    [] if one_folder else a.binaries,
    [] if one_folder else a.datas,
    [],
    exclude_binaries=one_folder,
    name='AI-Subtitle-Generator',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='assets/app.ico',
)
if one_folder:
    coll = COLLECT(
        exe,
        a.binaries,
        a.datas,
        strip=False,
        upx=False,
        name='AI-Subtitle-Generator',
    )
