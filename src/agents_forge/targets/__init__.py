"""Target platform compiler registry for AgentsForge."""

from __future__ import annotations

from agents_forge.data.constants import TargetPlatform
from agents_forge.targets.agents_md import AgentsMdCompiler
from agents_forge.targets.antigravity import AntigravityCompiler
from agents_forge.targets.base import TargetCompiler
from agents_forge.targets.gemini_cli import GeminiCliCompiler

COMPILERS: dict[TargetPlatform, TargetCompiler] = {
    TargetPlatform.ANTIGRAVITY: AntigravityCompiler(),
    TargetPlatform.GEMINI_CLI: GeminiCliCompiler(),
    TargetPlatform.AGENTS_MD: AgentsMdCompiler(),
}


def get_compiler(target: TargetPlatform) -> TargetCompiler:
    """Return the registered compiler for a target platform."""
    compiler = COMPILERS.get(target)
    if compiler is None:
        raise ValueError(f"No compiler registered for target {target!r}")
    return compiler
