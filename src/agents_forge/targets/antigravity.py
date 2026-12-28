"""Antigravity plugin compiler (`plugin.json`, `rules/`, `skills/`, `README.md`)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from agents_forge.data.constants import (
    AGENTS_MD_FILENAME,
    ANTIGRAVITY_ALLOWED_MANIFEST_KEYS,
    ANTIGRAVITY_MANIFEST_FILENAME,
    ANTIGRAVITY_MAX_RULE_BYTES,
    ANTIGRAVITY_MAX_SUGGESTED_PROMPTS,
    MARKDOWN_EXTENSION,
    RULES_DIR_NAME,
    RuleTrigger,
    TargetPlatform,
)
from agents_forge.models import CompiledFile, ResolvedPlugin, RuleSpec
from agents_forge.targets.base import (
    encode_json,
    encode_text,
    format_frontmatter_markdown,
    join_rule_bodies,
    render_plugin_readme,
    render_skill_files,
)


def _check_rule_size(label: str, payload: bytes) -> None:
    if len(payload) > ANTIGRAVITY_MAX_RULE_BYTES:
        raise ValueError(
            f"Antigravity rule {label!r} is {len(payload):,} bytes, exceeding the "
            f"{ANTIGRAVITY_MAX_RULE_BYTES:,}-byte per-file cap"
        )


def _format_scoped_rule(rule: RuleSpec) -> bytes:
    meta: dict[str, Any] = {"trigger": rule.trigger.value}
    if rule.trigger == RuleTrigger.GLOB:
        meta["globs"] = ", ".join(rule.globs)
    if rule.trigger == RuleTrigger.MODEL_DECISION:
        meta["description"] = rule.description
    return format_frontmatter_markdown(meta, rule.body)


class AntigravityCompiler:
    """Compile a canonical plugin bundle into an Antigravity plugin directory."""

    @property
    def platform(self) -> TargetPlatform:
        return TargetPlatform.ANTIGRAVITY

    def compile(self, plugin: ResolvedPlugin) -> tuple[tuple[CompiledFile, ...], tuple[str, ...]]:
        spec = plugin.spec
        warnings: list[str] = []

        manifest: dict[str, Any] = {
            "name": spec.id,
            "displayName": spec.display_name,
            "version": spec.version,
            "description": spec.description,
        }
        if spec.author:
            manifest["author"] = spec.author
        if spec.suggested_prompts:
            prompts = list(spec.suggested_prompts[:ANTIGRAVITY_MAX_SUGGESTED_PROMPTS])
            if len(spec.suggested_prompts) > ANTIGRAVITY_MAX_SUGGESTED_PROMPTS:
                warnings.append(
                    f"Antigravity displays at most {ANTIGRAVITY_MAX_SUGGESTED_PROMPTS} suggestedPrompts; "
                    f"truncated from {len(spec.suggested_prompts)}"
                )
            manifest["suggestedPrompts"] = prompts
        if spec.disabled:
            manifest["disabled"] = True

        # Guard against emitting keys silently ignored by Antigravity's plugin loader.
        extra_keys = set(manifest) - ANTIGRAVITY_ALLOWED_MANIFEST_KEYS
        if extra_keys:
            raise ValueError(f"Unsupported Antigravity manifest key(s): {sorted(extra_keys)}")

        files: list[CompiledFile] = [
            CompiledFile(relative_path=Path(ANTIGRAVITY_MANIFEST_FILENAME), content=encode_json(manifest)),
            render_plugin_readme(plugin, self.platform),
        ]

        always_on_rules = [r for r in plugin.rules if r.trigger == RuleTrigger.ALWAYS_ON]
        scoped_rules = [r for r in plugin.rules if r.trigger != RuleTrigger.ALWAYS_ON]

        if always_on_rules:
            content = encode_text(join_rule_bodies(always_on_rules))
            rel = Path(RULES_DIR_NAME) / AGENTS_MD_FILENAME
            _check_rule_size(rel.as_posix(), content)
            files.append(CompiledFile(relative_path=rel, content=content))

        for rule in scoped_rules:
            content = _format_scoped_rule(rule)
            rel = Path(RULES_DIR_NAME) / f"{rule.id}{MARKDOWN_EXTENSION}"
            _check_rule_size(rel.as_posix(), content)
            files.append(CompiledFile(relative_path=rel, content=content))

        files.extend(render_skill_files(plugin.skills))
        return tuple(files), tuple(warnings)
