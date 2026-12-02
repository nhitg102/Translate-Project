"""Fast path: check launcher state, then start PySide6 without a terminal."""
from __future__ import annotations

import ctypes
import hashlib
import json
import os
import subprocess
import sys
import traceback
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LAUNCHER_VERSION = "uv-launcher-v1"
STATE_PATH = ROOT / ".launcher" / "setup-uv.json"
MAIN_PYTHON = ROOT / ".venv" / "Scripts" / "python.exe"
VI_PYTHON = ROOT / ".venv-vietocr" / "Scripts" / "python.exe"


def requirements_hashes(root: Path = ROOT) -> dict[str, str]:
    """Return SHA256 hashes for requirements files, irrespective of file order."""
    files = list(root.glob("requirements*.txt"))
    req_dir = root / "requirements"
    if req_dir.is_dir():
        files.extend(req_dir.rglob("*.txt"))
    return {
        path.relative_to(root).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in files
    }


def needs_setup(root: Path = ROOT) -> bool:
    state_path = root / ".launcher" / "setup-uv.json"
    if not (root / ".venv" / "Scripts" / "python.exe").is_file():
        return True
    if not (root / ".venv-vietocr" / "Scripts" / "python.exe").is_file():
        return True
    try:
        state = json.loads(state_path.read_text(encoding="ascii"))
        return not (
            state.get("version") == LAUNCHER_VERSION
            and state.get("requirements") == requirements_hashes(root)
        )
    except (OSError, ValueError, TypeError):
        return True


def start_setup(root: Path = ROOT) -> None:
    command = root / "Launch-Translate.cmd"
    if not command.is_file():
        raise FileNotFoundError(f"Launcher installer missing: {command}")
    subprocess.Popen(
        ["cmd.exe", "/c", str(command)],
        cwd=str(root),
        creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0),
    )


def main() -> int:
    os.chdir(ROOT)
    sys.path.insert(0, str(ROOT))
    if needs_setup(ROOT):
        start_setup(ROOT)
        return 0
    from src.main import main as start_translation_app

    return int(start_translation_app() or 0)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception:
        log_dir = ROOT / ".launcher" / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        log_path = log_dir / "startup-error.log"
        with log_path.open("a", encoding="utf-8") as out:
            out.write(f"\n==== {datetime.now().isoformat(timespec='seconds')} ====\n")
            out.write(traceback.format_exc())
        if sys.platform == "win32":
            ctypes.windll.user32.MessageBoxW(
                None,
                "TNT Translate failed to start.\nSee log:\n" + str(log_path),
                "TNT Translate",
                0x10,
            )
        raise
