# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_all

datas = [
    ('D:/D_Drive/Job_search_apply_agent/frontend/dist', 'frontend/dist'),
    ('D:/D_Drive/Job_search_apply_agent/agent/config', 'agent/config'),
    ('D:/D_Drive/Job_search_apply_agent/shared', 'shared'),
]
binaries = []
hiddenimports = [
    'uvicorn', 'uvicorn.logging', 'uvicorn.loops', 'uvicorn.loops.auto',
    'uvicorn.protocols', 'uvicorn.protocols.http', 'uvicorn.protocols.http.auto',
    'uvicorn.protocols.websockets', 'uvicorn.protocols.websockets.auto',
    'uvicorn.lifespan', 'uvicorn.lifespan.on',
    'fastapi', 'starlette', 'pydantic', 'httpx', 'groq',
    'playwright', 'playwright.sync_api', 'yaml', 'dotenv',
    'openpyxl', 'pypdf', 'rich', 'schedule', 'argon2', 'webview',
]

for pkg in ['playwright', 'fastapi', 'starlette', 'backend', 'agent', 'webview']:
    tmp_ret = collect_all(pkg)
    datas += tmp_ret[0]
    binaries += tmp_ret[1]
    hiddenimports += tmp_ret[2]

a = Analysis(
    ['D:/D_Drive/Job_search_apply_agent/desktop_launcher.py'],
    pathex=['D:/D_Drive/Job_search_apply_agent'],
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

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='AutoApplyAI',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='AutoApplyAI_v2',
)
