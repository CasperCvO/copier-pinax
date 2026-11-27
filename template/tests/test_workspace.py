from pathlib import Path

import pinax
from pinax.cli import main
from pinax.config import CONFIG_PATH, load_config


def test_pinax_package_is_available() -> None:
    assert callable(main)
    assert pinax.RELEASE_SCHEMA_VERSION == 2


def test_workspace_governance_files_present() -> None:
    root = Path(__file__).resolve().parents[1]
    assert (root / ".copier-answers.yml").is_file()
    ignore = (root / "data/.gitignore").read_text(encoding="utf-8").splitlines()
    assert "processed/" in ignore
    assert "current" in ignore
    assert "state/.lock" in ignore
    if (root / CONFIG_PATH).is_file():
        load_config(root)
