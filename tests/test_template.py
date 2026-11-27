import json
import os
import subprocess
import tomllib
from pathlib import Path

import pytest
import yaml
from copier import run_copy

ANSWERS = {
    "project_name": 'Client "Alpha" Ingestion',
    "project_slug": "client_alpha_ingestion",
    "organization_name": 'Architecture "Ops" Office',
    "confidentiality": "restricted",
    "python_version": "3.13",
}


REPO_ROOT = Path(__file__).resolve().parents[1]


def render(tmp_path: Path, data: dict, name: str = "rendered") -> Path:
    destination = tmp_path / name
    run_copy(
        str(REPO_ROOT),
        destination,
        data=data,
        defaults=True,
        unsafe=False,
        vcs_ref="HEAD",
    )
    return destination


def test_default_render_is_thin_operator_workspace(tmp_path: Path) -> None:
    destination = render(tmp_path, ANSWERS)

    pyproject = tomllib.loads((destination / "pyproject.toml").read_text(encoding="utf-8"))
    assert pyproject["project"]["name"] == "client-alpha-ingestion"
    assert pyproject["project"]["requires-python"] == ">=3.13"
    assert pyproject["project"]["dependencies"] == ["pinax[ui]"]
    assert pyproject["tool"]["uv"]["package"] is False
    assert pyproject["tool"]["uv"]["sources"]["pinax"] == {
        "git": "https://github.com/CasperCvO/pinax.git",
        "tag": "v0.1.0",
    }

    justfile = (destination / "justfile").read_text(encoding="utf-8")
    for recipe in ("init:", "crawl:", "triage:", "extract:", "review:", "publish:"):
        assert recipe in justfile

    data_ignore = (destination / "data/.gitignore").read_text(encoding="utf-8").splitlines()
    assert data_ignore == ["processed/", "current", "state/.lock"]
    assert not any("etl.yml" in line or "triage.csv" in line for line in data_ignore)

    agents_md = (destination / "AGENTS.md").read_text(encoding="utf-8")
    assert "workspace operator" in agents_md
    assert "triage.csv" in agents_md
    assert "review.csv" in agents_md
    for forbidden in ("LaTeX", "reports/main.tex", "handoff.schema.json"):
        assert forbidden not in agents_md

    readme = (destination / "README.md").read_text(encoding="utf-8")
    assert "TMPDIR" in readme
    assert "tmpfs" in readme
    assert "data/current" in readme
    assert "ARCHON_CORPUS_DIR" in readme

    # Verify the template stays thin (no embedded ETL modules or notebooks).
    assert not (destination / "src").exists()
    assert not (destination / "analysis").exists()
    assert not (destination / "reports").exists()


def test_validators_reject_invalid_slug_and_python_below_313(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="not a keyword"):
        run_copy(
            str(REPO_ROOT),
            tmp_path / "bad-slug",
            data={**ANSWERS, "project_slug": "class"},
            defaults=True,
            unsafe=False,
            vcs_ref="HEAD",
        )

    with pytest.raises(ValueError, match="3.13"):
        run_copy(
            str(REPO_ROOT),
            tmp_path / "bad-python",
            data={**ANSWERS, "python_version": "3.12"},
            defaults=True,
            unsafe=False,
            vcs_ref="HEAD",
        )


def test_every_rendered_structured_file_parses(tmp_path: Path) -> None:
    destination = render(tmp_path, ANSWERS)
    checked = 0
    for path in destination.rglob("*"):
        if not path.is_file():
            continue
        if path.suffix in {".yml", ".yaml"}:
            yaml.safe_load(path.read_text(encoding="utf-8"))
            checked += 1
        elif path.suffix == ".json":
            json.loads(path.read_text(encoding="utf-8"))
            checked += 1
        elif path.suffix == ".toml":
            tomllib.loads(path.read_text(encoding="utf-8"))
            checked += 1
    assert checked >= 2  # .copier-answers.yml and pyproject.toml

    answers = yaml.safe_load(
        (destination / ".copier-answers.yml").read_text(encoding="utf-8")
    )
    assert answers["project_name"] == 'Client "Alpha" Ingestion'
    assert answers["organization_name"] == 'Architecture "Ops" Office'


RENDERED_SMOKE = pytest.mark.skipif(
    os.environ.get("RENDERED_SMOKE") != "1",
    reason="set RENDERED_SMOKE=1 to uv-sync and check a rendered workspace",
)


@RENDERED_SMOKE
def test_rendered_workspace_sync_tests_and_lint(tmp_path: Path) -> None:
    sibling_pinax = Path(__file__).resolve().parents[2] / "pinax"
    pinax_url = os.environ.get("PINAX_GIT_URL") or (
        sibling_pinax.as_uri()
        if sibling_pinax.is_dir()
        else "https://github.com/CasperCvO/pinax.git"
    )
    destination = render(tmp_path, {**ANSWERS, "pinax_git_url": pinax_url}, "smoke")
    env = {
        key: value
        for key, value in os.environ.items()
        if key not in {"VIRTUAL_ENV", "UV_PROJECT_ENVIRONMENT"}
    }
    for argv in (
        ["uv", "run", "--python", "3.13", "pytest", "-q"],
        ["uv", "run", "--python", "3.13", "ruff", "check", "."],
        ["uv", "run", "--python", "3.13", "pinax", "--help"],
    ):
        proc = subprocess.run(
            argv,
            cwd=destination,
            env=env,
            capture_output=True,
            text=True,
            timeout=900,
        )
        assert proc.returncode == 0, (
            f"{argv} failed in {destination}\n"
            f"stdout:\n{proc.stdout[-3000:]}\nstderr:\n{proc.stderr[-3000:]}"
        )
