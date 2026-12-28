"""Standalone `AGENTS.md` compiler for universal always-on rules (and repo self-dogfooding)."""

from __future__ import annotations

from pathlib import Path

from agents_forge.data.constants import AGENTS_MD_FILENAME, RuleTrigger, TargetPlatform
from agents_forge.models import CompiledFile, ResolvedPlugin
from agents_forge.targets.base import encode_text, join_rule_bodies


class AgentsMdCompiler:
    """Compile a plugin's always-on rules into a single standalone `AGENTS.md` file."""

    @property
    def platform(self) -> TargetPlatform:
        return TargetPlatform.AGENTS_MD

    def compile(self, plugin: ResolvedPlugin) -> tuple[tuple[CompiledFile, ...], tuple[str, ...]]:
        warnings: list[str] = []
        always_on_rules = [r for r in plugin.rules if r.trigger == RuleTrigger.ALWAYS_ON]
        scoped_rules = [r for r in plugin.rules if r.trigger != RuleTrigger.ALWAYS_ON]

        if not always_on_rules:
            raise ValueError(f"Plugin {plugin.spec.id!r} has no always_on rules to emit into {AGENTS_MD_FILENAME}")
        if scoped_rules:
            skipped = ", ".join(r.id for r in scoped_rules)
            warnings.append(f"Skipped non-always_on rule(s) for standalone {AGENTS_MD_FILENAME}: {skipped}")
        if plugin.skills:
            skipped = ", ".join(s.name for s in plugin.skills)
            warnings.append(f"Skipped skill(s) for standalone {AGENTS_MD_FILENAME}: {skipped}")

        content = encode_text(join_rule_bodies(always_on_rules))
        return (CompiledFile(relative_path=Path(AGENTS_MD_FILENAME), content=content),), tuple(warnings)
