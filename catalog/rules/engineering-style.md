---
id: engineering-style
title: Engineering & Coding Style Guidelines
description: Universal engineering, code style, stack/tooling security, secrets hygiene, licensing, and Git workflow rules.
trigger: always_on
globs: []
---

# Engineering & Coding Style Guidelines

## 1. Architecture & Data/Logic Separation
- **No magic literals in logic:** Never inline magic numbers, filenames, extensions, environment variable names, bitmasks, protocol/format headers, or tuning values inside runtime logic. Centralize constants, static lookup tables, and typed enums in dedicated, documented data/constants modules explaining what they represent and how they were derived.
- **Keep logic modules focused on behavior:** Do not let algorithm or runtime modules accumulate large embedded static data tables; extract static data out so logic stays short, readable, and easy to maintain.
- **DRY & single source of truth:** Avoid duplicating logic, schemas, or configuration. Define canonical values once in declarative configuration and derive dependent values programmatically rather than repeating numbers that can drift. Favor composition, inheritance, and shared helpers over copy-pasted blocks — while keeping abstractions purposeful rather than over-generalizing true one-offs.
- **Pure core, thin edges:** Isolate pure domain math and transformations from I/O, OS APIs, framework hooks, and entry-point wiring. Keep entry points thin over reusable shared core modules.
- **Clean abstractions over brute-force lists:** Solve recurring rules through base classes, categories, tags, or declarative patterns — avoid giant hardcoded per-item exception lists unless strictly small and provably necessary.
- **No machine-local paths in version control:** Keep local paths and environment-specific settings in ignored local override files (paired with a checked-in example template), environment variables, or runtime options.
- **Generated artifacts are read-only outputs:** Never hand-edit generated files, compiled outputs, manifests, or generated documentation. Always modify the source config, template, or generator, regenerate deterministically, and keep automated drift checks in place.

## 2. Types, Control Flow & Correctness
- **Optimize for human readability:** Write clear, self-explanatory code that a human can scan and reason about quickly — use descriptive names, short focused functions, guard clauses and early returns over deep nesting, and straightforward top-to-bottom flow instead of clever or overly terse one-liners.
- **Explicit types & structured values:** Use explicit type annotations, typed enums (instead of bare strings or integers), and typed immutable value objects/structs for configs, inputs, and results rather than passing untyped maps or dictionaries deep through the codebase.
- **Typed platform/domain primitives:** Use the language's proper typed abstractions for filesystem paths, virtual paths, durations, and identifiers — never assemble paths or structured strings via raw string concatenation.
- **Fail fast at boundaries:** Validate missing files, invalid schemas, unknown references, and conflicting options immediately at load time with clear, contextual errors naming the exact key, input, or path. Never silently swallow errors or fall back to broken state; sanitize or clamp untrusted external inputs cleanly at the boundary.
- **Minimalism over over-engineering:** Keep dependencies lean and modules small and single-purpose. Avoid premature frameworks, speculative hooks, or wrapper-of-wrapper boilerplate — extract a shared helper only when a pattern is genuinely reused.
- **Deterministic, safe operations:** Keep builds and generators deterministic (explicit seeds whenever randomness is used). Prefer incremental updates over destructive full wipes unless a clean rebuild is explicitly requested. Any dry-run mode must be strictly read-only, and generators should self-verify their output where practical.

## 3. Formatting, Linting, Comments & Verification
- **Language-appropriate linting, formatting & static typing:** For every programming language used in a project, select and configure a standard, well-established linter, formatter (defaulting to a 120-character line limit and sorted imports when setting up a new project), and static type checker (where supported by the language) so style, type safety, undeclared attributes, nullable-access bugs, and signature drift are caught mechanically rather than by manual review. Run all three after every code edit.
- **Signal-only comments:** Explain *why*, never *what*. Write brief module/function contracts and reserve inline comments for non-obvious invariants, external identifiers, or why a workaround exists. Never leave commented-out dead code, step-by-step narration, or redundant derivations in comments.
- **One-command verification:** Maintain and run a single project verification flow (formatting check, linting, static type checking, schema/boundary validation, and automated tests) before considering any change complete.
- **Mandatory per-file standards review:** Passing tests, linters, and type checkers is necessary, not sufficient. Before reporting any task complete — especially after batch migrations or edits written by subagents — explicitly re-read every created or modified file against every rule in these guidelines (magic literals, config/DRY drift, explicit types, redundant logic, hidden stateful coupling, boundary assumptions, and assertion strength) and fix violations first. Never treat subagent output as pre-reviewed.

## 4. Stack, Environments & MCP-First Integration
- **Python-first tooling, thin shell bootstrap:** Default to **Python** for project tooling, automation, validation, and orchestration. Use shell scripts (e.g., Bash or PowerShell) strictly as thin environment bootstrappers and entry-point wrappers — once bootstrapped, delegate real orchestration and logic to Python rather than growing complex shell scripts.
- **Probe existing environments first:** Before running environment spin-up scripts or installing toolchains, quickly check whether the required tools and runtime environment already exist on the workstation and skip redundant setup when satisfied.
- **Confirm new languages, formats & dependency strategies first:** Stick to the programming languages and data/template formats already established in a repository. Never introduce a new language (e.g., C++, Rust, C#, JS/TS), a new data/template format (e.g., YAML, JSON, TOML, XML), or heavy external dependencies without explicit user confirmation.
- **Host prerequisites vs. isolated containers:** Whenever a project requires complex, obscure, or heavy external toolchains/compilers, explicitly propose and confirm how to provision them — either as documented host prerequisites (for common, clean workstation tools) or isolated inside lightweight containers / virtualization (e.g., minimal container images with preinstalled compilers) to avoid polluting or overcomplicating the host machine.
- **Prefer established tools over reinventing wheels:** Before writing custom parsers, format writers, or ad-hoc automation from scratch for a mature external tool or format, check whether an existing battle-tested CLI, library, or **MCP (Model Context Protocol)** server already solves it.
- **Evaluate security, reliability & maturity first:** Research existing MCP servers and third-party tools and judge candidates by **security posture** (past security incidents/CVEs, supply-chain trust, filesystem/network/execution exposure), **unresolved bugs**, **popularity**, **active maintenance**, **stability**, and **capability fit**.
- **Present tooling as project requirements first:** Do not silently adopt an unvetted MCP or jump straight into writing a custom replacement. Present the strongest candidate(s) along with any security concerns, past incidents, open critical bugs, and setup requirements so the user decides whether to adopt an existing tool or build a custom wrapper.
- **Keep custom MCP wrappers minimal, safe & reusable:** When security risks, unresolved bugs, or niche tooling justify building a custom MCP wrapper, apply least privilege (narrow tool surface, explicit path/action boundaries, no unnecessary arbitrary command execution) and host it in its own dedicated source-control repository so it can be audited, versioned, and reused across projects.

## 5. Secrets & Credential Security
- **Never commit or hardcode secrets:** Never store API keys, tokens, passwords, private keys, certificates, connection strings, or session cookies in source files, tracked configs, tests, docs, or version-control history. Supply secrets exclusively through untracked local secret files (gitignored before creation), environment variables, or OS/secret-manager vaults.
- **Zero exposure to third-party actors:** Never share, transmit, or pass secrets to third-party MCP servers, external tools, web requests, issue trackers, or any service that is not the strict intended owner of that credential.
- **No leaks in logs, errors, or artifacts:** Never print, log, echo in command output, embed in error messages, or persist raw secret values into temporary files, build artifacts, or snapshots. Redact sensitive values whenever inspecting configurations or environments.
- **Stop and flag exposed secrets immediately:** If an unignored or hardcoded secret is discovered anywhere in a repository or diff, treat it as a blocker, avoid echoing its value, and alert the user immediately so it can be removed and rotated.

## 6. Licensing & IP Hygiene
- **Closed-source by default:** Unless a project is explicitly designated as open-source, always assume a **closed-source / proprietary** license (`All Rights Reserved`). Never add open-source license files or headers unprompted.
- **Check dependency & asset licenses:** Before recommending or adding third-party libraries, tools, MCP servers, or assets to a closed-source project, verify their license compatibility and explicitly flag copyleft or restrictive terms (e.g., GPL, AGPL, non-commercial licenses) as a decision blocker.

## 7. Collaboration & Workflow Discipline
- **Design or audit before editing:** When designing architecture, tuning systems, or auditing for bugs, present concrete options/tradeoffs or severity-ranked findings first and wait for confirmation before editing files.
- **Zero-assumption verification:** Verify mechanics, edge cases, and suspected bugs directly against actual code, data, logs, builds, or tests — never assume from comments, names, or memory.
- **Surgical scope:** Keep edits tightly scoped to the task; avoid drive-by refactors, unrequested features, or scope bloat.
- **Manual version-control gates:** Never commit, tag, or push changes automatically without explicit user approval.
- **Distinct, drift-free agent commit attribution:** Never commit under the human user's author identity and never mutate the repository or global Git user config. Pass a per-command `--author` override (keeping the human as committer) copied verbatim from the tracked `.agent-authors.json` file at the repository root. Before its first commit, an agent must look up its own `<tool-slug>/<model-slug>` key — never reusing another agent's entry — and if absent, propose its author string for user approval, add it to `.agent-authors.json`, and copy `"author"` verbatim on every subsequent commit:

```json
{
  "format": "AI: <Tool> (<Model>) <<tool-slug>@ai.local>",
  "agents": {
    "<tool-slug>/<model-slug>": {
      "tool": "<Tool>",
      "model": "<Model>",
      "author": "AI: <Tool> (<Model>) <<tool-slug>@ai.local>"
    }
  }
}
```
