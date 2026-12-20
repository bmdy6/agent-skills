"""Install the per-user macOS watcher. Roles must already exist locally."""
import os
from pathlib import Path
import plistlib
import subprocess
import sys


def main():
    if sys.platform != "darwin":
        raise SystemExit("macOS only")
    home = Path.home()
    root = home / ".agents/prompts"
    roles = [root / f"{name}-role.md" for name in ("hermes", "pi")]
    core = home / ".codex/AGENTS.md"
    if not all(p.is_file() for p in [core, *roles]):
        raise SystemExit("Prepare the shared core and both private role files first")
    label = "local.xiaoliang.prompt-refresh"
    domain = f"gui/{os.getuid()}"
    script = root / "refresh.py"
    plist = home / "Library/LaunchAgents" / (label + ".plist")
    source = Path(__file__).with_name("refresh.py")
    settings = dict(Label=label, ProgramArguments=[sys.executable, "-I", str(script), "--apply"],
                    WatchPaths=[str(p.resolve()) for p in [core, *roles]], RunAtLoad=True,
                    ThrottleInterval=5)
    files = [(script, source.read_bytes()), (plist, plistlib.dumps(settings))]
    for path, data in files:
        if path.is_symlink() or (path.exists() and path.read_bytes() != data):
            raise SystemExit(f"Review and back up local changes before replacing {path}")
    (home / ".cursor/rules").mkdir(parents=True, exist_ok=True)
    for path, data in files:
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            with path.open("xb") as handle:
                os.fchmod(handle.fileno(), 0o600)
                handle.write(data)
    subprocess.run(settings["ProgramArguments"], check=True)
    if subprocess.run(["launchctl", "print", domain + "/" + label],
                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode:
        subprocess.run(["launchctl", "bootstrap", domain, str(plist)], check=True)


if __name__ == "__main__":
    main()
