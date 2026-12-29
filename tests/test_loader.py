"""Unit tests for frontmatter parsing, catalog loading, and fail-fast schema validation."""

from __future__ import annotations

from pathlib import Path

import pytest

from agents_forge.data.constants import RuleTrigger
from agents_forge.loader import (
    discover_plugin_ids,
    load_plugin_spec,
    load_rule,
    load_skill,
    parse_frontmatter_markdown,
    resolve_plugin,
)


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def test_parse_frontmatter_rejects_missing_delimiters(tmp_path: Path) -> None:
    bad = _write(tmp_path / "rule.md", "# No frontmatter\n")
    with pytest.raises(ValueError, match="frontmatter opening"):
        parse_frontmatter_markdown(bad)


def test_load_rule_validates_glob_trigger_consistency(tmp_path: Path) -> None:
    _write(
        tmp_path / "catalog" / "rules" / "bad-glob.md",
        "---\nid: bad-glob\ntitle: Bad\ndescription: Missing globs\ntrigger: glob\nglobs: []\n---\n\nBody\n",
    )
    with pytest.raises(ValueError, match="requires at least one entry"):
        load_rule("bad-glob", tmp_path)

    _write(
        tmp_path / "catalog" / "rules" / "bad-always.md",
        (
            "---\nid: bad-always\ntitle: Bad\ndescription: Stray glob\n"
            "trigger: always_on\nglobs:\n  - '**/*.py'\n---\n\nBody\n"
        ),
    )
    with pytest.raises(ValueError, match="only allowed when trigger"):
        load_rule("bad-always", tmp_path)


def test_load_skill_discovers_extra_asset_files(tmp_path: Path) -> None:
    skill_dir = tmp_path / "catalog" / "skills" / "demo-skill"
    _write(skill_dir / "SKILL.md", "---\nname: demo-skill\ndescription: Demo workflow.\n---\n\n# Demo\n")
    _write(skill_dir / "scripts" / "helper.py", "print('ok')\n")
    _write(skill_dir / "references" / "notes.md", "# Notes\n")

    skill = load_skill("demo-skill", tmp_path)
    assert skill.name == "demo-skill"
    assert [rel.as_posix() for rel, _ in skill.extra_files] == ["scripts/helper.py", "references/notes.md"]


def test_resolve_plugin_rejects_stubbed_agents_and_mcp(tmp_path: Path) -> None:
    _write(
        tmp_path / "catalog" / "rules" / "base.md",
        "---\nid: base\ntitle: Base\ndescription: Base rule.\ntrigger: always_on\n---\n\n# Base\n",
    )
    _write(
        tmp_path / "plugins" / "demo" / "plugin.yaml",
        (
            "id: demo\ndisplay_name: Demo\nversion: 1.0.0\nlicense: All Rights Reserved\n"
            "description: Demo plugin.\ninclude:\n  rules: [base]\n  mcp: [some-mcp]\n"
        ),
    )
    with pytest.raises(NotImplementedError, match="MCP compilation is currently stubbed"):
        resolve_plugin("demo", tmp_path)


def test_repo_engineering_plugin_loads_cleanly() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    assert "engineering" in discover_plugin_ids(repo_root)

    spec = load_plugin_spec("engineering", repo_root)
    assert spec.id == "engineering"
    assert spec.license == "MIT"

    resolved = resolve_plugin("engineering", repo_root)
    assert len(resolved.rules) == 1
    assert resolved.rules[0].trigger == RuleTrigger.ALWAYS_ON


def test_repo_bethesda_modding_plugin_loads_cleanly() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    assert "bethesda-modding" in discover_plugin_ids(repo_root)

    spec = load_plugin_spec("bethesda-modding", repo_root)
    assert spec.id == "bethesda-modding"
    assert spec.license == "MIT"

    resolved = resolve_plugin("bethesda-modding", repo_root)
    assert len(resolved.rules) == 1
    assert resolved.rules[0].id == "bethesda-modding"
    assert resolved.rules[0].trigger == RuleTrigger.ALWAYS_ON
