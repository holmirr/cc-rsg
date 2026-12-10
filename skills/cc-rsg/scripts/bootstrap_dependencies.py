"""Bootstrap optional source-map dependencies into a user-scoped target."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from importlib.metadata import PackageNotFoundError, version
from importlib.util import find_spec
from pathlib import Path

REQUIREMENTS_PATH = Path(__file__).with_name("requirements-source-map.txt")
REQUIRED_VERSIONS = {
    "tree-sitter": "0.25.2",
    "tree-sitter-typescript": "0.23.2",
}


def dependency_target() -> Path:
    cache_root = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache"))
    python_tag = sys.implementation.cache_tag or f"python-{sys.version_info.major}{sys.version_info.minor}"
    return cache_root / "cc-rsg" / "python-deps" / python_tag


def dependencies_available() -> bool:
    if find_spec("tree_sitter") is None or find_spec("tree_sitter_typescript") is None:
        return False
    try:
        return all(version(package) == expected for package, expected in REQUIRED_VERSIONS.items())
    except PackageNotFoundError:
        return False


def _activate_target(target: Path) -> bool:
    target_text = str(target)
    if target_text not in sys.path:
        sys.path.insert(0, target_text)
    return dependencies_available()


def _installer_command() -> list[str] | None:
    if find_spec("pip") is not None:
        return [sys.executable, "-m", "pip", "install"]
    pip = shutil.which("pip3") or shutil.which("pip")
    if pip:
        return [pip, "install"]
    uv = shutil.which("uv")
    if uv:
        return [uv, "pip", "install", "--python", sys.executable]
    return None


def ensure_source_map_dependencies(enabled: bool = True) -> str | None:
    """Install fixed parser dependencies when absent and return a warning on failure."""
    if dependencies_available():
        return None

    target = dependency_target()
    if target.is_dir() and _activate_target(target):
        return None

    if not enabled:
        return "tree-sitter dependencies are unavailable; automatic installation is disabled"

    installer = _installer_command()
    if installer is None:
        return (
            "tree-sitter dependencies are unavailable and no pip/uv installer was found; "
            "install requirements-source-map.txt to enable detailed extraction"
        )

    try:
        target.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [
                *installer,
                "--upgrade",
                "--target",
                str(target),
                "-r",
                str(REQUIREMENTS_PATH),
            ],
            check=True,
        )
    except (OSError, subprocess.CalledProcessError) as exc:
        return f"tree-sitter dependency bootstrap failed: {exc}"

    if not _activate_target(target):
        return f"tree-sitter dependencies installed in {target} could not be imported"
    return None
