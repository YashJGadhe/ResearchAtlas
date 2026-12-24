# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_submodules

# We collect submodules for the main libraries
hiddenimports = ['fastapi', 'starlette', 'pydantic', 'uvicorn']
hiddenimports += collect_submodules('fastapi')
hiddenimports += collect_submodules('uvicorn')
hiddenimports += collect_submodules('app')

# --- CRITICAL FIX: Add APScheduler and SQLAlchemy ---
hiddenimports += ['apscheduler']
hiddenimports += ['sqlalchemy']
hiddenimports += ['apscheduler.jobstores.sqlalchemy']
hiddenimports += ['apscheduler.jobstores.memory']
hiddenimports += ['apscheduler.executors.pool']
hiddenimports += ['apscheduler.triggers.cron']
hiddenimports += ['apscheduler.triggers.interval']

a = Analysis(
    ['launcher.py'],
    pathex=[],
    binaries=[],
    datas=[('dist', 'dist'), ('app', 'app'), ('.env', '.')],
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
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
    name='ResearchAtlas',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,  # <--- CHANGED TO TRUE FOR DEBUGGING
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)