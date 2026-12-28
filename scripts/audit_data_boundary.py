"""AST audit ensuring runtime logic modules do not accumulate oversized inline static data tables."""

from __future__ import annotations

import ast
from pathlib import Path
import sys

from agents_forge.data.constants import MAX_INLINE_CONST_LINES
from agents_forge.loader import find_repo_root


def main() -> int:
    repo_root = find_repo_root(Path(__file__).resolve().parent)
    pkg_dir = repo_root / "src" / "agents_forge"
    violations: list[str] = []

    print("Runtime module embedded-data boundary audit:")
    for py_file in sorted(pkg_dir.rglob("*.py")):
        if "data" in py_file.relative_to(pkg_dir).parts:
            continue
        source = py_file.read_text(encoding="utf-8")
        tree = ast.parse(source)
        rel = py_file.relative_to(pkg_dir).as_posix()
        flagged: list[tuple[str, int]] = []
        for node in tree.body:
            if not isinstance(node, (ast.Assign, ast.AnnAssign)):
                continue
            target = node.targets[0] if isinstance(node, ast.Assign) else node.target
            if not isinstance(target, ast.Name) or target.id == "__all__":
                continue
            if not (target.id.isupper() or target.id.startswith("_")):
                continue
            span = (getattr(node, "end_lineno", node.lineno) or node.lineno) - node.lineno + 1
            if span > MAX_INLINE_CONST_LINES:
                flagged.append((target.id, span))
                violations.append(
                    f"{rel}:{node.lineno} `{target.id}` spans {span} lines "
                    f"(limit {MAX_INLINE_CONST_LINES}) — move to `agents_forge/data/`"
                )
        status = "OK" if not flagged else f"WARN {flagged}"
        print(f"  {rel:28s} {len(source.splitlines()):4d} lines | {status}")

    if violations:
        print("\nEmbedded-data boundary violations found:", file=sys.stderr)
        for violation in violations:
            print(f"  - {violation}", file=sys.stderr)
        return 1
    print("\nOK — All runtime logic modules respect the `data/` separation boundary.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
