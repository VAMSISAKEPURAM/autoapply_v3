"""
AutoApply AI - Automated PyInstaller Build Script
Bundles the complete Python agent, FastAPI web dashboard, and Playwright driver
into a standalone, distributable Windows desktop application folder (dist/AutoApplyAI).
"""

import os
import sys

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

import shutil
import subprocess
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
DIST_DIR = PROJECT_ROOT / "dist"
BUILD_DIR = PROJECT_ROOT / "build"
STATIC_DIR = PROJECT_ROOT / "src" / "web" / "static"
CONFIG_DIR = PROJECT_ROOT / "config"

# Locate Playwright driver package inside virtualenv
import playwright
PLAYWRIGHT_DIR = Path(playwright.__file__).parent
PLAYWRIGHT_DRIVER = PLAYWRIGHT_DIR / "driver"

def build():
    print("=" * 70)
    print("AutoApply AI - Starting Full Application Bundle Build")
    print("=" * 70)

    # 1. Clean previous build artifacts
    for d in [DIST_DIR, BUILD_DIR]:
        if d.exists():
            print(f"Cleaning previous {d.name} folder...")
            try:
                shutil.rmtree(d)
            except Exception as e:
                print(f"Notice: {e}")

    # 2. Construct PyInstaller command
    # Using --onedir mode for fastest startup and easy persistence of data/config/sessions
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--name=AutoApplyAI",
        "--noconfirm",
        "--clean",
        "--onedir",
        # Data files: Source;Destination
        f"--add-data={STATIC_DIR};src/web/static",
        f"--add-data={PLAYWRIGHT_DRIVER};playwright/driver",
        # Hidden imports
        "--hidden-import=uvicorn",
        "--hidden-import=uvicorn.logging",
        "--hidden-import=uvicorn.loops",
        "--hidden-import=uvicorn.loops.auto",
        "--hidden-import=uvicorn.protocols",
        "--hidden-import=uvicorn.protocols.http",
        "--hidden-import=uvicorn.protocols.http.auto",
        "--hidden-import=uvicorn.protocols.websockets",
        "--hidden-import=uvicorn.protocols.websockets.auto",
        "--hidden-import=uvicorn.lifespan",
        "--hidden-import=uvicorn.lifespan.on",
        "--hidden-import=fastapi",
        "--hidden-import=starlette",
        "--hidden-import=pydantic",
        "--hidden-import=playwright",
        "--hidden-import=playwright.sync_api",
        "--hidden-import=yaml",
        "--hidden-import=dotenv",
        "--hidden-import=openpyxl",
        "--hidden-import=docx",
        "--hidden-import=pypdf",
        "--hidden-import=rich",
        "--collect-all=playwright",
        "--collect-all=fastapi",
        "--collect-all=starlette",
        "--collect-all=src",
        # Entry point
        str(PROJECT_ROOT / "run.py")
    ]

    print("\nExecuting PyInstaller...")
    ret = subprocess.run(cmd, cwd=str(PROJECT_ROOT))
    if ret.returncode != 0:
        print(f"\n[ERROR] PyInstaller build failed with exit code {ret.returncode}")
        return False

    # 3. Post-processing: Copy user editable config files & directories
    out_dir = DIST_DIR / "AutoApplyAI"
    if not out_dir.exists():
        print(f"[ERROR] Output directory {out_dir} not found!")
        return False

    print("\nSetting up runtime directories in distribution folder...")
    out_config = out_dir / "config"
    out_config.mkdir(parents=True, exist_ok=True)

    # Copy settings.yaml and resume.txt
    for cfg_file in ["settings.yaml", "resume.txt"]:
        src_f = CONFIG_DIR / cfg_file
        if src_f.exists():
            shutil.copy2(src_f, out_config / cfg_file)
            print(f"  [OK] Copied config/{cfg_file}")

    # Copy .env if exists, or create default
    src_env = PROJECT_ROOT / ".env"
    if src_env.exists():
        shutil.copy2(src_env, out_dir / ".env")
        print("  [OK] Copied .env")
    else:
        example_env = PROJECT_ROOT / ".env.example"
        if example_env.exists():
            shutil.copy2(example_env, out_dir / ".env")
            print("  [OK] Created default .env from .env.example")

    # Create empty runtime directories
    for dname in ["data", "logs", "screenshots", "profiles", "reports", "data/sessions"]:
        (out_dir / dname).mkdir(parents=True, exist_ok=True)
        print(f"  [OK] Prepared {dname}/")

    # Add friendly launcher script inside the output folder
    launcher_bat = out_dir / "Start_AutoApply.bat"
    with open(launcher_bat, "w", encoding="utf-8") as f:
        f.write('@echo off\ncd /d "%~dp0"\nstart "" "AutoApplyAI.exe"\n')
    print("  [OK] Created Start_AutoApply.bat launcher")

    print("\n" + "=" * 70)
    print("[SUCCESS] Application successfully bundled.")
    print(f"Distribution folder: {out_dir}")
    print("To run the standalone app, double-click:")
    print(f"-> {out_dir / 'AutoApplyAI.exe'}")
    print("=" * 70)
    return True

if __name__ == "__main__":
    success = build()
    sys.exit(0 if success else 1)
