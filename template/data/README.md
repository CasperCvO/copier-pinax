# Workspace data layout

- `etl.yml`: operator-owned source definitions created by `just init` (`pinax init`). Never store secrets here — `rclone` remotes manage credentials in the operator's `rclone` configuration.
- `state/`: trackable curation records:
  - `triage.csv`: append-only Gate 1 (`approve` / `ignore`) log.
  - `review.csv`: append-only Gate 2 (`ready` / `superseded`) log.
  - `manifest.yml`: deterministic derived state rebuilt by `pinax` (never edit manually).
  - `.lock`: ignored POSIX `flock` lockfile (`state/.lock`).
- `processed/`: ignored pipeline scratch and artifacts (`etl/inventory.parquet`, `etl/staged/` SHA-256 Markdown, and immutable `etl/releases/<digest>/`).
- `current`: ignored symlink pointing atomically to the active immutable release under `processed/etl/releases/<digest>/`.

## Handoff to downstream analysis

Expose `data/current` **read-only** to downstream Archon analysis workspaces (via read-only bind mount or immutable read-only copy). Keep `data/etl.yml`, `data/state/`, `data/processed/etl/staged/`, and older releases outside the analyst workspace.
