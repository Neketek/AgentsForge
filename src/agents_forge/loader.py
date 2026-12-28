"""Fail-fast loaders and schema validators for canonical catalog items and plugin manifests."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from agents_forge.data.constants import (
    AGENTS_DIR_NAME,
    CATALOG_DIR_NAME,
    FRONTMATTER_DELIMITER,
    LF_NEWLINE,
    MARKDOWN_EXTENSION,
    MCP_DIR_NAME,
    PLUGIN_YAML_FILENAME,
    PLUGINS_DIR_NAME,
    PYPROJECT_FILENAME,
    RULES_DIR_NAME,
    SEMVER_PATTERN,
    SKILL_ASSET_SUBDIRS,
    SKILL_MD_FILENAME,
    SKILLS_DIR_NAME,
    SLUG_PATTERN,
    UTF8_ENCODING,
    RuleTrigger,
)
from agents_forge.models import PluginInclude, PluginSpec, ResolvedPlugin, RuleSpec, SkillSpec


def find_repo_root(start: Path | None = None) -> Path:
    """Locate repository root by walking upward for pyproject.toml."""
    current = (start or Path.cwd()).resolve()
    for candidate in (current, *current.parents):
        if (candidate / PYPROJECT_FILENAME).is_file():
            return candidate
    raise FileNotFoundError(f"Could not find {PYPROJECT_FILENAME} starting from {current}")


def parse_frontmatter_markdown(path: Path) -> tuple[dict[str, Any], str]:
    """Parse a Markdown file starting with a YAML frontmatter block (`--- ... ---`)."""
    raw = path.read_text(encoding=UTF8_ENCODING).replace("\r\n", LF_NEWLINE)
    lines = raw.split(LF_NEWLINE)
    if not lines or lines[0].strip() != FRONTMATTER_DELIMITER:
        raise ValueError(f"{path}: expected YAML frontmatter opening '{FRONTMATTER_DELIMITER}' on line 1")

    closing_idx = next(
        (idx for idx in range(1, len(lines)) if lines[idx].strip() == FRONTMATTER_DELIMITER),
        None,
    )
    if closing_idx is None:
        raise ValueError(f"{path}: missing closing frontmatter delimiter '{FRONTMATTER_DELIMITER}'")

    meta_text = LF_NEWLINE.join(lines[1:closing_idx])
    meta = yaml.safe_load(meta_text)
    if not isinstance(meta, dict):
        raise ValueError(f"{path}: frontmatter must parse as a YAML mapping")

    body = LF_NEWLINE.join(lines[closing_idx + 1 :]).strip()
    if not body:
        raise ValueError(f"{path}: Markdown instruction body must not be empty")
    return meta, body


def _load_yaml_mapping(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise FileNotFoundError(f"Config file not found: {path}")
    data = yaml.safe_load(path.read_text(encoding=UTF8_ENCODING))
    if not isinstance(data, dict):
        raise ValueError(f"{path}: expected a YAML mapping at top level")
    return data


def _require_str(mapping: dict[str, Any], key: str, source: Path) -> str:
    value = mapping.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{source}: required non-empty string field '{key}' is missing or invalid")
    return value.strip()


def _require_slug(value: str, field: str, source: Path) -> str:
    if not SLUG_PATTERN.match(value):
        raise ValueError(f"{source}: '{field}' must be lowercase kebab-case, got {value!r}")
    return value


def _optional_str_tuple(mapping: dict[str, Any], key: str, source: Path) -> tuple[str, ...]:
    raw = mapping.get(key, [])
    if raw is None:
        return ()
    if not isinstance(raw, list) or not all(isinstance(item, str) and item.strip() for item in raw):
        raise ValueError(f"{source}: '{key}' must be a list of non-empty strings")
    return tuple(item.strip() for item in raw)


def load_rule(rule_id: str, repo_root: Path) -> RuleSpec:
    """Load and validate a canonical rule from catalog/rules/<rule_id>.md."""
    _require_slug(rule_id, "rule_id", repo_root)
    path = repo_root / CATALOG_DIR_NAME / RULES_DIR_NAME / f"{rule_id}{MARKDOWN_EXTENSION}"
    if not path.is_file():
        raise FileNotFoundError(f"Catalog rule not found: {path}")

    meta, body = parse_frontmatter_markdown(path)
    declared_id = _require_slug(_require_str(meta, "id", path), "id", path)
    if declared_id != rule_id:
        raise ValueError(f"{path}: frontmatter id {declared_id!r} does not match filename stem {rule_id!r}")

    title = _require_str(meta, "title", path)
    description = _require_str(meta, "description", path)
    raw_trigger = _require_str(meta, "trigger", path)
    try:
        trigger = RuleTrigger(raw_trigger)
    except ValueError as exc:
        valid = ", ".join(t.value for t in RuleTrigger)
        raise ValueError(f"{path}: invalid trigger {raw_trigger!r} (expected one of: {valid})") from exc

    globs = _optional_str_tuple(meta, "globs", path)
    if trigger == RuleTrigger.GLOB and not globs:
        raise ValueError(f"{path}: trigger '{RuleTrigger.GLOB}' requires at least one entry in 'globs'")
    if trigger != RuleTrigger.GLOB and globs:
        raise ValueError(f"{path}: 'globs' is only allowed when trigger is '{RuleTrigger.GLOB}'")

    return RuleSpec(
        id=declared_id,
        title=title,
        description=description,
        trigger=trigger,
        globs=globs,
        body=body,
        source_path=path,
    )


def load_skill(skill_id: str, repo_root: Path) -> SkillSpec:
    """Load and validate a canonical skill from catalog/skills/<skill_id>/SKILL.md."""
    _require_slug(skill_id, "skill_id", repo_root)
    skill_dir = repo_root / CATALOG_DIR_NAME / SKILLS_DIR_NAME / skill_id
    skill_md = skill_dir / SKILL_MD_FILENAME
    if not skill_md.is_file():
        raise FileNotFoundError(f"Catalog skill not found: {skill_md}")

    meta, body = parse_frontmatter_markdown(skill_md)
    name = _require_slug(_require_str(meta, "name", skill_md), "name", skill_md)
    if name != skill_id:
        raise ValueError(f"{skill_md}: frontmatter name {name!r} must match folder name {skill_id!r}")
    description = _require_str(meta, "description", skill_md)

    extra_files: list[tuple[Path, Path]] = []
    for subdir_name in SKILL_ASSET_SUBDIRS:
        subdir = skill_dir / subdir_name
        if not subdir.is_dir():
            continue
        for asset in sorted(p for p in subdir.rglob("*") if p.is_file()):
            extra_files.append((asset.relative_to(skill_dir), asset))

    return SkillSpec(
        id=skill_id,
        name=name,
        description=description,
        body=body,
        source_dir=skill_dir,
        extra_files=tuple(extra_files),
    )


def load_plugin_spec(plugin_id: str, repo_root: Path) -> PluginSpec:
    """Load and validate a plugin bundle manifest from plugins/<plugin_id>/plugin.yaml."""
    _require_slug(plugin_id, "plugin_id", repo_root)
    manifest_path = repo_root / PLUGINS_DIR_NAME / plugin_id / PLUGIN_YAML_FILENAME
    raw = _load_yaml_mapping(manifest_path)

    declared_id = _require_slug(_require_str(raw, "id", manifest_path), "id", manifest_path)
    if declared_id != plugin_id:
        raise ValueError(f"{manifest_path}: id {declared_id!r} must match directory name {plugin_id!r}")

    display_name = _require_str(raw, "display_name", manifest_path)
    version = _require_str(raw, "version", manifest_path)
    if not SEMVER_PATTERN.match(version):
        raise ValueError(f"{manifest_path}: invalid SemVer version {version!r}")

    description = _require_str(raw, "description", manifest_path)
    author_raw = raw.get("author")
    if author_raw is not None and (not isinstance(author_raw, str) or not author_raw.strip()):
        raise ValueError(f"{manifest_path}: 'author' must be a non-empty string when provided")
    author = author_raw.strip() if isinstance(author_raw, str) else None

    license_name = _require_str(raw, "license", manifest_path)
    suggested_prompts = _optional_str_tuple(raw, "suggested_prompts", manifest_path)

    disabled = raw.get("disabled", False)
    if not isinstance(disabled, bool):
        raise ValueError(f"{manifest_path}: 'disabled' must be a boolean")

    include_raw = raw.get("include")
    if not isinstance(include_raw, dict):
        raise ValueError(f"{manifest_path}: required mapping 'include' is missing or invalid")

    include = PluginInclude(
        rules=_optional_str_tuple(include_raw, RULES_DIR_NAME, manifest_path),
        skills=_optional_str_tuple(include_raw, SKILLS_DIR_NAME, manifest_path),
        agents=_optional_str_tuple(include_raw, AGENTS_DIR_NAME, manifest_path),
        mcp=_optional_str_tuple(include_raw, MCP_DIR_NAME, manifest_path),
    )

    return PluginSpec(
        id=declared_id,
        display_name=display_name,
        version=version,
        description=description,
        author=author,
        license=license_name,
        suggested_prompts=suggested_prompts,
        disabled=disabled,
        include=include,
        source_path=manifest_path,
    )


def resolve_plugin(plugin_id: str, repo_root: Path) -> ResolvedPlugin:
    """Load a plugin manifest and resolve all referenced catalog items."""
    spec = load_plugin_spec(plugin_id, repo_root)
    if spec.include.agents:
        raise NotImplementedError(
            f"{spec.source_path}: subagent compilation is currently stubbed; got agents={list(spec.include.agents)}"
        )
    if spec.include.mcp:
        raise NotImplementedError(
            f"{spec.source_path}: MCP compilation is currently stubbed; got mcp={list(spec.include.mcp)}"
        )

    rules = tuple(load_rule(rid, repo_root) for rid in spec.include.rules)
    skills = tuple(load_skill(sid, repo_root) for sid in spec.include.skills)
    if not rules and not skills:
        raise ValueError(f"{spec.source_path}: plugin must include at least one rule or skill")

    return ResolvedPlugin(spec=spec, rules=rules, skills=skills, agents=(), mcp_servers=())


def discover_plugin_ids(repo_root: Path) -> tuple[str, ...]:
    """Return sorted plugin IDs discovered under plugins/."""
    plugins_dir = repo_root / PLUGINS_DIR_NAME
    if not plugins_dir.is_dir():
        return ()
    return tuple(sorted(p.name for p in plugins_dir.iterdir() if p.is_dir() and (p / PLUGIN_YAML_FILENAME).is_file()))
