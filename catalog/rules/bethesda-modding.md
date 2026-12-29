---
id: bethesda-modding
title: Bethesda Creation Engine Modding Guidelines
description: Universal, game-agnostic rules for Bethesda Creation Engine modding (Fallout 4, Skyrim SE/AE) across plugins, runtime patchers, assets, MO2 VFS, and MCP-backed tooling.
trigger: always_on
globs: []
---

# Bethesda Creation Engine Modding Guidelines

## 1. MCP-First Tooling & External Integrations
- **Use `BethesdaMCP` (`bethesda-mutagen_mcp`) for all game data:** Inspect plugins, load-order overrides, conflict stacks, `NPC_` template chains, leveled lists, and virtual `BSA`/`BA2`/MO2 assets through `BethesdaMCP` (Mutagen) rather than writing ad-hoc binary ESM/ESP/STRINGS unpackers or raw record byte packers.
- **Generated SDK for programmatic builds:** Drive repeatable plugin builds and validators through the generated `bethesda-mcp-client` package pinned to a release archive or tag in project dependencies (override locally with an editable install only while actively developing `BethesdaMCP`). Keep handshake version checks enabled so client/binary drift fails fast.
- **Visual verification with headless Blender:** When modifying 3D meshes, FaceGen `.nif` geometry, or textures, delegate offline portrait/mesh previews to headless Blender rather than guessing visual outcomes from numbers alone.
- **Never commit game data or local paths:** Keep base game installs, MO2 directories, and executable overrides in gitignored local config files or environment variables; never commit extracted vanilla records, archives, or strings.

## 2. Conflict-Free & Data-Driven Mod Architecture
- **Minimize record conflicts first:** Prefer patchless asset replacements (preserving exact vanilla block and headpart EditorIDs so zero `.esp` is required) or runtime patchers (e.g. RobCo Patcher, SPID, SkyPatcher, KID) before authoring `.esp` record overrides.
- **Lightweight plugin invariants:** When a plugin is required, prefer ESL-flagged plugins within ESL local FormID bounds, zero scripts unless truly necessary, zero unintended `NPC_` edits, and preserved FormIDs across versions for mid-save safety.
- **Separate data, structure, and generated outputs:** Store tunable balance values, mappings, and presets in declarative configuration (supporting inheritance and shared anchors), keep builder/template logic purely structural, and treat rendered `.esp`, `.ini`, `.nif`/`.dds`, and documentation files as read-only generated outputs.
- **Clean master hygiene:** Build plugins deterministically against clean vanilla + DLC masters only — never allow third-party MO2 mods to leak into build reads or master lists (explicitly pin `sourcePlugin` and enforce `allowedMasters`).
- **Strict determinism:** Use deterministic 1-to-1 mappings and byte-deterministic plugin writes (no unseeded randomness in distribution or generation).

## 3. Creation Engine & MO2 VFS Invariants
- **Separate virtual and host path types:** Use Windows-style virtual paths (`PureWindowsPath`) for in-game `Data\` / `BSA` / `BA2` / `.nif` asset paths and native `Path` objects for host filesystem paths — never build virtual paths via raw string concatenation.
- **Respect MO2 VFS precedence:** Always resolve winning assets and plugin records across the full precedence stack (`overwrite` > active MO2 mods > loose `Data` > `BSA`/`BA2` archives) and audit conflict losers after deploying.
- **Known engine traps:**
  - *Localization:* Overridden localized `.esm` records written into unlocalized `.esp` plugins must emit clean resolved text, never raw string-table IDs.
  - *Conditions:* Never leave a trailing `OR` flag on the final condition in a condition chain.
  - *NPC templates:* Inspect full `NPC_` template inheritance flags (Traits, Stats, SpellList, FaceGen) and leveled-template chains before trusting on-disk record fields.
  - *Mesh & FaceGen seams:* Preserve vanilla topology constraints, locked neck-seam vertices, and exact original headpart block names when transforming meshes.
- **Mid-save lifecycle honesty:** Account for save-baked engine state (e.g. perk ability spells attach/detach only on perk add/remove; already-spawned NPCs retain baked stats until cell respawn) and document any mid-save caveats clearly for users.

## 4. Verification, Deployment & Release Hygiene
- **Config-driven self-verification:** Verify every generated plugin programmatically against its source config (never hardcode tuning numbers or raw FormKeys in assertions), checking ESL/header invariants, zero validation errors, and byte-determinism (`--check`). Visually inspect rendered previews for asset changes.
- **Safe MO2 deployment:** Preserve `meta.ini` and unrelated files, prune stale outputs cleanly (preferring incremental manifest diff-cleaning for heavy asset builds and dev junctions vs. real production copies where helpful).
- **Safe packaging & concise changelogs:** Verify packaged `.esp` files begin with a real `TES4` header (preventing accidental Git LFS pointer zips), and lead player-facing changelogs with clear **Update Instructions** and concise, non-technical **Changes**.
