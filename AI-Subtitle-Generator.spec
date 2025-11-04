# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_all

datas = []
binaries = []
hiddenimports = ['whisper', 'tkinterdnd2']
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
    excludes=[
        # Exclude unnecessary PyTorch distributed modules (reduces warnings)
        'torch.distributed._shard',
        'torch.distributed._sharded_tensor',
        'torch.distributed._sharding_spec',
        'torch.distributed.checkpoint',
        'torch.distributed.pipelining',
        'torch.distributed.rpc',
        'torch.distributed.elastic',
        'torch.distributed.fsdp',
        'torch.distributed.tensor',
        'torch.testing',
        'torch.onnx',
        'torch.quantization',
        'torch.jit',
        'torch.profiler',
        'torch.utils.benchmark',
        'torch.utils.tensorboard',
        'torch.utils.model_zoo',
        'torch.utils.model_dump',
        'torch.utils.viz',
        'torch.utils.bottleneck',
        'torch.utils.bundled_inputs',
        'torch.utils.mobile_optimizer',
        'torch.export',
        'torch.fx',
        'torch.ao',
        'torch.backends._coreml',
        'torch.backends._nnapi',
        'torch.backends.xeon',
        'torch.contrib',
        'torch.cuda.comm',
        'torch.xpu',
        'torch.distributed',
        'tensorboard',
        'tensorflow',
    ],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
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
)
