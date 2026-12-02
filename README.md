# Copier Pinax

[![Copier](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/copier-org/copier/master/img/badge/badge-grayscale-inverted-border-teal.json)](https://github.com/copier-org/copier)

Thin Copier template for per-engagement [Pinax](https://github.com/CasperCvO/pinax) document ingestion and curation workspaces. Generated workspaces pin `pinax[ui]` and provide operator governance (`AGENTS.md`, `justfile`, `data/.gitignore`, and documentation) while leaving the ETL engine and Gate 1/Gate 2 Marimo apps inside `pinax`.

## Create a workspace

```bash
uvx copier copy <template-url-or-path> ../my-ingestion-workspace
```

Copier stores generation answers in `.copier-answers.yml` (`_src_path` and `_commit`) so tagged template releases can later be applied with `copier update`. Avoid passing `.` from a local checkout — pass a Git URL or an absolute path such as `"$PWD"` instead.

For local testing against a sibling `pinax` checkout before pushing a tag to GitHub:

```bash
uv sync --python 3.13
uv run copier copy --defaults -d pinax_git_url=file:///home/casper/Projects/pinax "$PWD" ../my-ingestion-workspace
```

In the generated workspace:

```bash
cd ../my-ingestion-workspace
uv sync --python 3.13
just init       # creates data/etl.yml + data/state/{triage.csv,manifest.yml}
# edit data/etl.yml to configure local or rclone sources
just crawl      # metadata-only inventory snapshot
just triage     # Gate 1 Marimo UI: approve or ignore revisions
just extract    # single-fetch extraction (vision_mode="off")
just review     # Gate 2 Marimo UI: ready or superseded
just publish    # immutable release + data/current symlink
```

## Platform constraints & policy

- **Target OS:** POSIX / Linux (Fedora-tested; state locking relies on `fcntl.flock`, and `data/current` flips atomically via symlink).
- **No Copier tasks:** Generation runs completely offline with `unsafe=False`; environments are initialized explicitly with `uv sync`.
- **Tmpfs scratch:** Extraction fetches raw bytes into a temporary directory. When raw bytes must not touch swap-backed disk, point `TMPDIR` at a `tmpfs` mount (`SIGKILL` or power loss can leave scratch files behind outside `finally` cleanup).
- **Read-only downstream handoff:** Expose `data/current` read-only to downstream `copier-archon` analysis projects (bind mount or immutable copy); never grant downstream analysts access to `data/etl.yml`, `data/state/`, `data/processed/etl/staged/`, or `rclone` credentials.

## Develop the template

```bash
uv sync --python 3.13
uv run ruff check .
uv run pytest -v
```

To also run `uv sync`, `pytest`, `ruff check`, and `pinax --help` inside a freshly rendered workspace against a local `pinax` checkout:

```bash
RENDERED_SMOKE=1 PINAX_GIT_URL=file:///home/casper/Projects/pinax uv run pytest -v
```
