"""Integration tests for Antigravity, Gemini CLI, and standalone AGENTS.md compilation."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from agents_forge.builder import build_plugin
from agents_forge.data.constants import (
    ANTIGRAVITY_ALLOWED_MANIFEST_KEYS,
    ANTIGRAVITY_MAX_RULE_BYTES,
    TargetPlatform,
)
from agents_forge.loader import parse_frontmatter_markdown


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _seed_sample_repo(root: Path) -> None:
    _write(
        root / "catalog" / "rules" / "core.md",
        "---\nid: core\ntitle: Core\ndescription: Core rules.\ntrigger: always_on\n---\n\n# Core\n\n- Be clean.\n",
    )
    _write(
        root / "catalog" / "rules" / "py-only.md",
        (
            "---\nid: py-only\ntitle: Python\ndescription: Python rules.\n"
            "trigger: glob\nglobs:\n  - '**/*.py'\n---\n\n# Python\n\n- Use typing.\n"
        ),
    )
    _write(
        root / "catalog" / "skills" / "release-check" / "SKILL.md",
        "---\nname: release-check\ndescription: Run release checks.\n---\n\n# Release Check\n\n1. Verify.\n",
    )
    _write(root / "catalog" / "skills" / "release-check" / "scripts" / "run.py", "print(1)\n")
    _write(
        root / "plugins" / "sample" / "plugin.yaml",
        (
            "id: sample\n"
            "display_name: Sample Pack\n"
            "version: 1.2.3\n"
            "author: Tester\n"
            "license: All Rights Reserved\n"
            "description: Sample bundle.\n"
            "suggested_prompts:\n"
            "  - Prompt 1\n"
            "  - Prompt 2\n"
            "  - Prompt 3\n"
            "  - Prompt 4\n"
            "include:\n"
            "  rules:\n"
            "    - core\n"
            "    - py-only\n"
            "  skills:\n"
            "    - release-check\n"
        ),
    )


def test_antigravity_target_emits_valid_manifest_rules_and_skills(tmp_path: Path) -> None:
    _seed_sample_repo(tmp_path)

    summary = build_plugin("sample", TargetPlatform.ANTIGRAVITY, tmp_path)
    assert summary.written == 6
    assert summary.unchanged == 0
    assert any("truncated from 4" in w for w in summary.warnings)

    manifest = json.loads((summary.output_dir / "plugin.json").read_text(encoding="utf-8"))
    assert set(manifest).issubset(ANTIGRAVITY_ALLOWED_MANIFEST_KEYS)
    assert manifest["name"] == "sample"
    assert len(manifest["suggestedPrompts"]) == 3

    agents_md = (summary.output_dir / "rules" / "AGENTS.md").read_text(encoding="utf-8")
    assert not agents_md.startswith("---")
    assert "# Core" in agents_md

    meta, body = parse_frontmatter_markdown(summary.output_dir / "rules" / "py-only.md")
    assert meta["trigger"] == "glob"
    assert meta["globs"] == "**/*.py"
    assert "# Python" in body

    assert (summary.output_dir / "skills" / "release-check" / "SKILL.md").is_file()
    assert (summary.output_dir / "skills" / "release-check" / "scripts" / "run.py").is_file()

    # Incremental second build skips unchanged files, and check mode passes.
    second = build_plugin("sample", TargetPlatform.ANTIGRAVITY, tmp_path)
    assert second.written == 0
    assert second.unchanged == 6

    verified = build_plugin("sample", TargetPlatform.ANTIGRAVITY, tmp_path, check=True)
    assert verified.drifted == ()


def test_gemini_cli_target_lowers_scoped_rules_to_skills(tmp_path: Path) -> None:
    _seed_sample_repo(tmp_path)

    summary = build_plugin("sample", TargetPlatform.GEMINI_CLI, tmp_path)
    assert any("lowered rule 'py-only' to a skill" in w for w in summary.warnings)

    manifest = json.loads((summary.output_dir / "gemini-extension.json").read_text(encoding="utf-8"))
    assert manifest == {"name": "sample", "version": "1.2.3", "contextFileName": "GEMINI.md"}
    assert "# Core" in (summary.output_dir / "GEMINI.md").read_text(encoding="utf-8")
    assert (summary.output_dir / "skills" / "py-only" / "SKILL.md").is_file()
    assert (summary.output_dir / "skills" / "release-check" / "SKILL.md").is_file()


def test_dry_run_is_strictly_read_only_and_custom_out_does_not_prune(tmp_path: Path) -> None:
    _seed_sample_repo(tmp_path)

    dry = build_plugin("sample", TargetPlatform.ANTIGRAVITY, tmp_path, dry_run=True)
    assert dry.written == 6
    assert not dry.output_dir.exists()

    custom_dir = tmp_path / "custom_repo"
    sentinel = _write(custom_dir / "keep_me.txt", "do not delete")
    build_plugin("sample", TargetPlatform.AGENTS_MD, tmp_path, output_dir=custom_dir)
    assert sentinel.is_file()
    assert (custom_dir / "AGENTS.md").is_file()


def test_antigravity_rejects_oversized_rule(tmp_path: Path) -> None:
    oversized = "x" * (ANTIGRAVITY_MAX_RULE_BYTES + 10)
    _write(
        tmp_path / "catalog" / "rules" / "huge.md",
        f"---\nid: huge\ntitle: Huge\ndescription: Too large.\ntrigger: always_on\n---\n\n{oversized}\n",
    )
    _write(
        tmp_path / "plugins" / "big" / "plugin.yaml",
        (
            "id: big\ndisplay_name: Big\nversion: 1.0.0\n"
            "license: All Rights Reserved\ndescription: Big.\ninclude:\n  rules: [huge]\n"
        ),
    )
    with pytest.raises(ValueError, match="exceeding"):
        build_plugin("big", TargetPlatform.ANTIGRAVITY, tmp_path, dry_run=True)


def test_repo_root_agents_md_matches_compiled_engineering_plugin() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    summary = build_plugin(
        "engineering",
        TargetPlatform.AGENTS_MD,
        repo_root,
        output_dir=repo_root,
        check=True,
    )
    assert summary.drifted == ()
