"""Prepare Rentron's persistent working directory, then start the bot."""

import os
import shutil
import sys
from pathlib import Path


def prepare_state(app_dir: Path, state_dir: Path) -> None:
    app_dir = app_dir.resolve()
    state_dir = state_dir.resolve()
    state_dir.mkdir(parents=True, exist_ok=True)
    for name in ("data", "snapshots", "riskroster", ".gnupg"):
        (state_dir / name).mkdir(exist_ok=True)
    (state_dir / ".gnupg").chmod(0o700)

    defaults = app_dir / "defaults" / "data"
    if defaults.is_dir():
        for source in defaults.rglob("*"):
            if source.is_file():
                target = state_dir / "data" / source.relative_to(defaults)
                target.parent.mkdir(parents=True, exist_ok=True)
                if not target.exists():
                    shutil.copy2(source, target)

    for name in ("responses.json", "privacy.md"):
        source = app_dir / name
        target = state_dir / name
        if source.is_file() and not target.exists():
            shutil.copy2(source, target)

    data_link = app_dir / "data"
    if data_link.is_symlink():
        if data_link.resolve() != (state_dir / "data").resolve():
            raise RuntimeError(f"{data_link} points outside Rentron state")
    elif data_link.exists():
        raise RuntimeError(f"{data_link} must be a link to persistent state")
    else:
        data_link.symlink_to(state_dir / "data", target_is_directory=True)

    for name in ("application_errors.log", "feedback_audit.log"):
        log_link = app_dir / name
        target = state_dir / name
        if log_link.is_symlink():
            if log_link.resolve() != target.resolve():
                raise RuntimeError(f"{log_link} points outside Rentron state")
        elif log_link.exists():
            raise RuntimeError(f"{log_link} must be a link to persistent state")
        else:
            log_link.symlink_to(target)


def main() -> None:
    app_dir = Path(os.getenv("RENTRON_APP_DIR", "/app"))
    state_dir = Path(os.getenv("RENTRON_STATE_DIR", "/state"))
    prepare_state(app_dir, state_dir)
    os.environ["HOME"] = str(state_dir)
    os.chdir(state_dir)
    os.execv(sys.executable, [sys.executable, str(app_dir / "bot.py")])


if __name__ == "__main__":
    main()
