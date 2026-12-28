"""Gemini CLI extension compiler (`gemini-extension.json`, `GEMINI.md`, `skills/`, `README.md`)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from agents_forge.data.constants import (
    GEMINI_CLI_MANIFEST_FILENAME,
    GEMINI_MD_FILENAME,
    SKILL_MD_FILENAME,
    SKILLS_DIR_NAME,
    RuleTrigger,
    TargetPlatform,
)
from agents_forge.models import CompiledFile, ResolvedPlugin
from agents_forge.targets.base import (
    encode_json,
    encode_text,
    format_frontmatter_markdown,
    join_rule_bodies,
    render_plugin_readme,
    render_skill_files,
)


class GeminiCliCompiler:
    """Compile a canonical plugin bundle into a Gemini CLI extension directory."""

    @property
    def platform(self) -> TargetPlatform:
        return TargetPlatform.GEMINI_CLI

    def compile(self, plugin: ResolvedPlugin) -> tuple[tuple[CompiledFile, ...], tuple[str, ...]]:
        spec = plugin.spec
        warnings: list[str] = []

        always_on_rules = [r for r in plugin.rules if r.trigger == RuleTrigger.ALWAYS_ON]
        scoped_rules = [r for r in plugin.rules if r.trigger != RuleTrigger.ALWAYS_ON]

        manifest: dict[str, Any] = {
            "name": spec.id,
            "version": spec.version,
        }
        if always_on_rules:
            manifest["contextFileName"] = GEMINI_MD_FILENAME

        files: list[CompiledFile] = [
            CompiledFile(relative_path=Path(GEMINI_CLI_MANIFEST_FILENAME), content=encode_json(manifest)),
            render_plugin_readme(plugin, self.platform),
        ]

        if always_on_rules:
            files.append(
                CompiledFile(
                    relative_path=Path(GEMINI_MD_FILENAME),
                    content=encode_text(join_rule_bodies(always_on_rules)),
                )
            )

        existing_skill_names = {s.name for s in plugin.skills}
        files.extend(render_skill_files(plugin.skills))

        # Gemini CLI lacks glob-scoped rule frontmatter; lower conditional rules to on-demand skills.
        for rule in scoped_rules:
            if rule.id in existing_skill_names:
                raise ValueError(
                    f"Scoped rule {rule.id!r} collides with skill of the same name when lowering for Gemini CLI"
                )
            desc = rule.description
            if rule.globs:
                desc = f"{desc} (Applies to: {', '.join(rule.globs)})"
            skill_md = format_frontmatter_markdown({"name": rule.id, "description": desc}, rule.body)
            files.append(
                CompiledFile(relative_path=Path(SKILLS_DIR_NAME) / rule.id / SKILL_MD_FILENAME, content=skill_md)
            )
            warnings.append(
                f"Gemini CLI has no native '{rule.trigger.value}' rule trigger; lowered rule {rule.id!r} to a skill"
            )

        return tuple(files), tuple(warnings)
