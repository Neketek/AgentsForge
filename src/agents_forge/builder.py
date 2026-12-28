"""Incremental, deterministic build engine with read-only dry-run and drift-check modes."""

from __future__ import annotations

from pathlib import Path

from agents_forge.data.constants import DIST_DIR_NAME, TargetPlatform
from agents_forge.loader import resolve_plugin
from agents_forge.models import BuildSummary, CompiledFile
from agents_forge.targets import get_compiler


def default_output_dir(repo_root: Path, target: TargetPlatform, plugin_id: str) -> Path:
    """Default managed output directory: `dist/<target>/<plugin_id>/`."""
    return repo_root / DIST_DIR_NAME / target.value / plugin_id


def _prune_empty_dirs(root: Path) -> None:
    if not root.is_dir():
        return
    dirs = sorted((p for p in root.rglob("*") if p.is_dir()), key=lambda p: len(p.parts), reverse=True)
    for directory in dirs:
        try:
            if not any(directory.iterdir()):
                directory.rmdir()
        except OSError:
            pass


def _sync_compiled_files(
    files: tuple[CompiledFile, ...],
    output_dir: Path,
    *,
    prune: bool,
    dry_run: bool,
    check: bool,
) -> tuple[int, int, int, tuple[Path, ...]]:
    written = 0
    unchanged = 0
    removed = 0
    drifted: list[Path] = []

    expected_rels: set[Path] = set()
    for compiled in files:
        expected_rels.add(compiled.relative_path)
        dest = output_dir / compiled.relative_path
        if dest.is_file() and dest.read_bytes() == compiled.content:
            unchanged += 1
            continue
        if check:
            drifted.append(compiled.relative_path)
            continue
        if not dry_run:
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(compiled.content)
        written += 1

    if prune and output_dir.is_dir():
        for existing in sorted(p for p in output_dir.rglob("*") if p.is_file()):
            rel = existing.relative_to(output_dir)
            if rel not in expected_rels:
                if check:
                    drifted.append(rel)
                else:
                    if not dry_run:
                        existing.unlink()
                    removed += 1
        if not check and not dry_run and removed > 0:
            _prune_empty_dirs(output_dir)

    return written, unchanged, removed, tuple(drifted)


def build_plugin(
    plugin_id: str,
    target: TargetPlatform,
    repo_root: Path,
    *,
    output_dir: Path | None = None,
    prune: bool | None = None,
    dry_run: bool = False,
    check: bool = False,
) -> BuildSummary:
    """Resolve, compile, and write (or verify) a plugin bundle for one target platform.

    Safety rule: stale-file pruning defaults to True ONLY for managed `dist/<target>/<plugin>/`
    directories and defaults to False when a custom `output_dir` is supplied.
    """
    resolved = resolve_plugin(plugin_id, repo_root)
    compiler = get_compiler(target)
    files, warnings = compiler.compile(resolved)

    # Guard against duplicate output paths produced by a buggy compiler or colliding inputs.
    seen_paths: set[Path] = set()
    for compiled in files:
        if compiled.relative_path in seen_paths:
            raise ValueError(f"Duplicate output file path emitted: {compiled.relative_path.as_posix()}")
        seen_paths.add(compiled.relative_path)

    is_managed = output_dir is None
    dest_dir = default_output_dir(repo_root, target, plugin_id) if output_dir is None else output_dir
    should_prune = is_managed if prune is None else prune

    written, unchanged, removed, drifted = _sync_compiled_files(
        files,
        dest_dir,
        prune=should_prune,
        dry_run=dry_run,
        check=check,
    )
    return BuildSummary(
        plugin_id=plugin_id,
        target=target,
        output_dir=dest_dir,
        written=written,
        unchanged=unchanged,
        removed=removed,
        drifted=drifted,
        warnings=warnings,
    )
