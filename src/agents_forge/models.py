"""Immutable typed domain models for canonical catalog entries, plugins, and build outputs."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from agents_forge.data.constants import Capability, RuleTrigger, TargetPlatform


@dataclass(frozen=True)
class RuleSpec:
    """Canonical rule definition parsed from Markdown + YAML frontmatter."""

    id: str
    title: str
    description: str
    trigger: RuleTrigger
    globs: tuple[str, ...]
    body: str
    source_path: Path


@dataclass(frozen=True)
class SkillSpec:
    """Canonical skill definition parsed from SKILL.md + optional bundled asset folders."""

    id: str
    name: str
    description: str
    body: str
    source_dir: Path
    extra_files: tuple[tuple[Path, Path], ...]  # (relative_path_inside_skill, absolute_source_path)


@dataclass(frozen=True)
class AgentSpecStub:
    """Placeholder model for future harness-agnostic subagent specs."""

    id: str
    description: str
    capabilities: tuple[Capability, ...]
    prompt: str


@dataclass(frozen=True)
class McpServerStub:
    """Placeholder model for future harness-agnostic MCP server specs."""

    id: str
    description: str


@dataclass(frozen=True)
class PluginInclude:
    """Catalog references composed into a plugin bundle."""

    rules: tuple[str, ...]
    skills: tuple[str, ...]
    agents: tuple[str, ...]
    mcp: tuple[str, ...]


@dataclass(frozen=True)
class PluginSpec:
    """Canonical plugin bundle manifest parsed from plugins/<id>/plugin.yaml."""

    id: str
    display_name: str
    version: str
    description: str
    author: str | None
    license: str
    suggested_prompts: tuple[str, ...]
    disabled: bool
    include: PluginInclude
    source_path: Path


@dataclass(frozen=True)
class ResolvedPlugin:
    """Fully resolved plugin bundle with loaded catalog objects ready for compilation."""

    spec: PluginSpec
    rules: tuple[RuleSpec, ...]
    skills: tuple[SkillSpec, ...]
    agents: tuple[AgentSpecStub, ...]
    mcp_servers: tuple[McpServerStub, ...]


@dataclass(frozen=True)
class CompiledFile:
    """A single deterministic output artifact emitted by a target compiler."""

    relative_path: Path
    content: bytes


@dataclass(frozen=True)
class BuildSummary:
    """Result summary for compiling one plugin to one target platform."""

    plugin_id: str
    target: TargetPlatform
    output_dir: Path
    written: int
    unchanged: int
    removed: int
    drifted: tuple[Path, ...]
    warnings: tuple[str, ...]
