# AgentsForge

Vendor-agnostic, data-driven source of truth for AI agent rules, skills, and plugin bundles — compiled into platform-specific formats on demand.

## Architecture

- **Pure software configs (`YAML`):** Plugin bundle manifests (`plugins/<id>/plugin.yaml`) and future structured MCP definitions (`catalog/mcp/`).
- **AI instructions (`Markdown` + YAML frontmatter):** Canonical reusable rules (`catalog/rules/<id>.md`) and skills (`catalog/skills/<id>/SKILL.md` + optional `scripts/`, `references/`, `assets/`).
- **Target compilers (`src/agents_forge/targets/`):**
  - `antigravity` — emits `plugin.json` (strict schema check), `rules/AGENTS.md` + scoped `rules/<id>.md` (`<= 24 KB`), `skills/<id>/SKILL.md`, and `README.md`.
  - `gemini-cli` — emits `gemini-extension.json`, `GEMINI.md`, `skills/<id>/SKILL.md` (lowering scoped rules to skills with a warning), and `README.md`.
  - `agents-md` — emits a standalone `AGENTS.md` (used to dogfood and drift-check this repository's own `AGENTS.md`).

## Usage

```powershell
# Install/sync environment
uv sync

# List & validate canonical plugins
uv run aforge list
uv run aforge validate

# Build a plugin for specific targets (writes to dist/<target>/<plugin>/)
uv run aforge build --plugin engineering --target antigravity gemini-cli

# Dry-run or drift-check
uv run aforge build --plugin engineering --target antigravity --dry-run
uv run aforge build --plugin engineering --target agents-md --out . --check

# Run full verification pipeline
.\scripts\check_all.ps1
```

## License & Attribution

Copyright (c) 2026 **Mykyta Balakin**.

Licensed under the **MIT License** — see [`LICENSE`](./LICENSE) for details.
