"""Thin CLI entry point for AgentsForge (`aforge`)."""

from __future__ import annotations

import argparse
from collections.abc import Sequence
from pathlib import Path
import sys

from agents_forge.builder import build_plugin
from agents_forge.data.constants import TargetPlatform
from agents_forge.loader import discover_plugin_ids, find_repo_root, resolve_plugin

ALL_TARGETS: tuple[TargetPlatform, ...] = tuple(TargetPlatform)


def _resolve_targets(raw_targets: Sequence[str]) -> tuple[TargetPlatform, ...]:
    if not raw_targets or "all" in raw_targets:
        return ALL_TARGETS
    resolved: list[TargetPlatform] = []
    for item in raw_targets:
        target = TargetPlatform(item)
        if target not in resolved:
            resolved.append(target)
    return tuple(resolved)


def _resolve_plugins(raw_plugins: Sequence[str] | None, repo_root: Path) -> tuple[str, ...]:
    if raw_plugins:
        return tuple(raw_plugins)
    discovered = discover_plugin_ids(repo_root)
    if not discovered:
        raise ValueError(f"No plugins found under {repo_root}")
    return discovered


def _cmd_list(repo_root: Path) -> int:
    plugin_ids = discover_plugin_ids(repo_root)
    if not plugin_ids:
        print("No plugins found.")
        return 0
    for pid in plugin_ids:
        resolved = resolve_plugin(pid, repo_root)
        spec = resolved.spec
        print(
            f"{spec.id:20s} v{spec.version:8s} | "
            f"rules={len(resolved.rules)} skills={len(resolved.skills)} | {spec.display_name}"
        )
    return 0


def _cmd_validate(args: argparse.Namespace, repo_root: Path) -> int:
    plugin_ids = _resolve_plugins(args.plugin, repo_root)
    targets = _resolve_targets(args.target)
    for pid in plugin_ids:
        resolved = resolve_plugin(pid, repo_root)
        for target in targets:
            summary = build_plugin(pid, target, repo_root, dry_run=True)
            for warning in summary.warnings:
                print(f"  [WARN] {pid} ({target.value}): {warning}")
        print(
            f"[OK] {pid} v{resolved.spec.version} "
            f"(rules={len(resolved.rules)}, skills={len(resolved.skills)}, targets={len(targets)})"
        )
    return 0


def _cmd_build(args: argparse.Namespace, repo_root: Path) -> int:
    plugin_ids = _resolve_plugins(args.plugin, repo_root)
    targets = _resolve_targets(args.target)
    out_override = Path(args.out).resolve() if args.out else None

    if out_override is not None and (len(plugin_ids) != 1 or len(targets) != 1):
        raise ValueError("--out can only be used when building exactly one --plugin and one --target")

    failed = False
    for pid in plugin_ids:
        for target in targets:
            summary = build_plugin(
                pid,
                target,
                repo_root,
                output_dir=out_override,
                prune=True if args.prune else None,
                dry_run=args.dry_run,
                check=args.check,
            )
            for warning in summary.warnings:
                print(f"  [WARN] {pid} ({target.value}): {warning}")
            if args.check:
                if summary.drifted:
                    failed = True
                    names = ", ".join(p.as_posix() for p in summary.drifted)
                    print(f"[DRIFT] {pid} -> {target.value} ({summary.output_dir}): {names}")
                else:
                    print(f"[OK] {pid} -> {target.value} ({summary.unchanged} file(s) up to date)")
            else:
                tag = "DRY-RUN" if args.dry_run else "BUILT"
                print(
                    f"[{tag}] {pid} -> {target.value} ({summary.output_dir}): "
                    f"written={summary.written}, unchanged={summary.unchanged}, removed={summary.removed}"
                )
    return 1 if failed else 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="aforge", description="Compile canonical AI agent specs into target plugins.")
    parser.add_argument("--repo-root", type=Path, default=None, help="Override repository root directory.")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("list", help="List discovered canonical plugins.")

    val_p = sub.add_parser("validate", help="Validate canonical catalog, plugin manifests, and target compilations.")
    val_p.add_argument("--plugin", nargs="+", default=None, help="Plugin ID(s) to validate (default: all).")
    val_p.add_argument(
        "--target",
        nargs="+",
        default=["all"],
        choices=[*(t.value for t in TargetPlatform), "all"],
        help="Target platform(s) to compile-check (default: all).",
    )

    bld_p = sub.add_parser("build", help="Compile plugin(s) to target platform output directories.")
    bld_p.add_argument("--plugin", nargs="+", default=None, help="Plugin ID(s) to build (default: all).")
    bld_p.add_argument(
        "--target",
        nargs="+",
        default=["all"],
        choices=[*(t.value for t in TargetPlatform), "all"],
        help="Target platform(s) (default: all).",
    )
    bld_p.add_argument("--out", default=None, help="Custom output directory (requires single plugin & target).")
    bld_p.add_argument("--prune", action="store_true", help="Allow pruning stale files inside a custom --out folder.")
    bld_p.add_argument("--dry-run", action="store_true", help="Strictly read-only preview of planned writes.")
    bld_p.add_argument("--check", action="store_true", help="Verify output matches compiled artifacts without writing.")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        repo_root = args.repo_root.resolve() if args.repo_root else find_repo_root()
        if args.command == "list":
            return _cmd_list(repo_root)
        if args.command == "validate":
            return _cmd_validate(args, repo_root)
        if args.command == "build":
            return _cmd_build(args, repo_root)
    except (FileNotFoundError, ValueError, NotImplementedError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
