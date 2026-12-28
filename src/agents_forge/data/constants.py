"""Centralized layout constants, platform enums, validation patterns, and harness limits.

Every directory name, canonical filename, target-platform filename, size cap, and schema enum lives
here so runtime modules stay strictly algorithmic with zero inline magic literals.
"""

from __future__ import annotations

from enum import StrEnum
import re


class TargetPlatform(StrEnum):
    """Supported output compilation targets."""

    ANTIGRAVITY = "antigravity"
    GEMINI_CLI = "gemini-cli"
    AGENTS_MD = "agents-md"


class RuleTrigger(StrEnum):
    """Canonical activation modes for rule specifications."""

    ALWAYS_ON = "always_on"
    GLOB = "glob"
    MODEL_DECISION = "model_decision"
    MANUAL = "manual"


class Capability(StrEnum):
    """Abstract tool capabilities reserved for future harness-agnostic subagent specs."""

    FS_READ = "fs_read"
    FS_WRITE = "fs_write"
    SHELL = "shell"
    WEB_SEARCH = "web_search"


# --- Repository layout & canonical source filenames ---
PYPROJECT_FILENAME: str = "pyproject.toml"
CATALOG_DIR_NAME: str = "catalog"
PLUGINS_DIR_NAME: str = "plugins"
DIST_DIR_NAME: str = "dist"

RULES_DIR_NAME: str = "rules"
SKILLS_DIR_NAME: str = "skills"
AGENTS_DIR_NAME: str = "agents"
MCP_DIR_NAME: str = "mcp"

PLUGIN_YAML_FILENAME: str = "plugin.yaml"
SKILL_MD_FILENAME: str = "SKILL.md"
README_FILENAME: str = "README.md"
AGENTS_MD_FILENAME: str = "AGENTS.md"
GEMINI_MD_FILENAME: str = "GEMINI.md"

MARKDOWN_EXTENSION: str = ".md"
YAML_EXTENSION: str = ".yaml"
SKILL_ASSET_SUBDIRS: tuple[str, ...] = ("scripts", "references", "assets", "examples", "resources")

# --- Frontmatter parsing & validation patterns ---
FRONTMATTER_DELIMITER: str = "---"
UTF8_ENCODING: str = "utf-8"
LF_NEWLINE: str = "\n"
SECTION_SEPARATOR: str = "\n\n---\n\n"

# Lowercase kebab-case identifiers (required across Antigravity, Gemini CLI, and Agent Skills specs).
SLUG_PATTERN: re.Pattern[str] = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
SEMVER_PATTERN: re.Pattern[str] = re.compile(r"^\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?$")

# --- Antigravity target limits & schema constants (from official Antigravity plugin specification) ---
ANTIGRAVITY_MANIFEST_FILENAME: str = "plugin.json"
ANTIGRAVITY_MAX_RULE_BYTES: int = 24_000
ANTIGRAVITY_MAX_SUGGESTED_PROMPTS: int = 3
ANTIGRAVITY_ALLOWED_MANIFEST_KEYS: frozenset[str] = frozenset(
    {
        "name",
        "displayName",
        "version",
        "description",
        "author",
        "homepage",
        "repository",
        "logo",
        "suggestedPrompts",
        "disabled",
    }
)

# --- Gemini CLI extension manifest constants ---
GEMINI_CLI_MANIFEST_FILENAME: str = "gemini-extension.json"

# --- Embedded-data audit threshold ---
MAX_INLINE_CONST_LINES: int = 12
