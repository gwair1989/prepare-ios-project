# Documents and preservation

## Canonical instructions

Use the portable filenames `README.md`, `AGENTS.md` and `CLAUDE.md`. Inspect case variants and symlinks before creating anything. Preserve unrelated content; resolve conflicting instructions with the user when the intended rule is unclear.

For shared-only content, `CLAUDE.md -> AGENTS.md` is a relative link committed with the repository. Verify it resolves within the checkout and its bytes equal the canonical file; edit the canonical target rather than writing through the link. Merge shared rules from an existing CLAUDE file without losing unique content. If it contains Claude-specific imports or instructions, retain a thin CLAUDE entry point with `@AGENTS.md` and those instructions. This import is also the fallback when symlinks cannot be preserved. Keep an already verified loading arrangement; do not flatten host-specific rules into the shared file. See [hosts.md](hosts.md).

## Entry point content

Keep AGENTS brief enough to read at task start. Include the commands and non-obvious decisions that change agent behavior:

- Where the product scope, architecture and active specs live, with conditions for reading each.
- How to run the real build and verification, and where evidence is stored.
- Architecture boundaries and a real exemplary path when one exists.
- Effective accessibility feature states and a pointer to the saved policy, following [accessibility.md](accessibility.md). UI changes must consult that policy before choosing typography, adaptation work or checks.
- Ownership of shared files, local state and simulators.
- Completion criteria and excluded areas such as signing or production migrations when relevant.

Use nested instructions only when a subtree genuinely has different rules. Avoid full generated trees, tutorial prose, tool catalogs and duplicated policy. Instructions describe intent; scripts and tests enforce measurable rules.

README should help a new human start the project. Deeper documents hold product context, architecture, engineering choices, testing and troubleshooting. Prefer existing filenames and navigation. Empty speculative directories are not useful preparation.

## Instruction lifecycle and change scope

Start with the smallest useful ruleset. Add a rule for an accepted constraint or an observed recurring problem, not for every incidental mistake. Reconcile an existing rule before adding another; remove obsolete instructions when their underlying decision changes. Do not restate basic Swift conventions or copy whole implementations into AGENTS.

For a complex pattern, point to a real file or symbol, say when to read it and which decisions it illustrates. Existing code is evidence of practice, not permission to copy known defects or override accepted requirements. Keep examples current when the referenced implementation changes.

Generated instructions must give future tasks a short reading route: current entry point and applicable subtree rules, the relevant feature or policy, then focused source and tests. Read maps when the location is unknown and setup guides for setup/tooling work; open history only when needed to resolve the task. Keep accepted specs discoverable and use targeted sections of large files. Initial preparation still inspects the repository's setup. Reuse existing documents rather than requiring a new map or cheatsheet for every feature.

When rules change during an active task, reread the changed instructions and reassess affected decisions. This is a behavioral contract, not a guarantee of automatic reload; do not reread every reference for every tool call.

For normal tasks, apply conventions to new and substantively changed code and necessary related references. Report relevant violations outside the task without starting a project-wide refactor. An audit alone reports findings; an explicit audit-and-fix or migration request authorizes changes within its stated scope. When a convention changes, record its rationale, affected scope, exceptions and migration checks in the existing change or engineering document, not a new rule registry.

Resolve conflicting requested behavior and rules using current user intent and accepted decisions. Ask only about consequential ambiguity. Do not introduce aliases or wrappers solely to disguise a conflict; compatibility aliases with a real requirement remain valid.

For important conventions, identify an actual check: an existing linter, test, focused script or review of the diff against the architecture guide. Record that outcome separately from build/test results, including unverified rules and accepted exceptions. A short task can use a brief evidence paragraph; do not create a universal architecture checker or duplicate testing documentation.

## Saved decisions

The engineering profile records: architecture and evidence/confirmation, SDD choice, directory roles, deployment baseline, documentation language, CI provider, required gates, allowed setup scope, concurrency limit, the per-feature accessibility policy and deferred product decisions. The accessibility record includes the fixed text baseline, implementation location and deferred work, using [accessibility.md](accessibility.md). Runtime UDIDs, logs and absolute host paths belong in ignored local state.

On rerun compare desired state with existing state before editing. Preserve manual additions. Never append a second rules block to avoid reconciling the first. A migration of the canonical spec location must leave a pointer, not two maintained copies.

## Ongoing maintenance

Preparation must leave a maintenance contract for subsequent agents, not only initial documents. Put a concise obligation in AGENTS and use existing documentation conventions for the detailed mapping. Preserve the user's language and established paths.

At task start identify affected documentation in the task plan, or explain no impact. During implementation record agreed decisions, new constraints and verified operational knowledge. Before completion compare the delivered change with canonical documents, repair relevant omissions/stale instructions, validate affected links/commands and record the documentation outcome in task evidence. A small task needs only a brief record; do not force a new document or a cosmetic edit.

Map behavior to the selected SDD specs; architecture to the architecture guide; setup/commands to README and development docs; verification policy to testing docs; durable choices to the engineering profile; agent rules to AGENTS. Update navigation after moving files. Avoid duplicate normative specs or a growing task diary in AGENTS.

When code and docs disagree, determine intended behavior from accepted requirements and user decisions. Do not rewrite a requirement merely to bless a bug. Mark unresolved assumptions and ask only about consequential ambiguity; do not declare that part complete while a material discrepancy remains.

Update current guides in place. Preserve historical research and verification scope, dates and results; create new evidence for new code, or append a dated correction for a factual error. Previous passing checks are not evidence for subsequent changes. Shared documentation and main specs need an agreed integrator during concurrent work; reread current content and preserve other contributors' edits.

Official references, when compatibility needs checking:

- https://agents.md
- https://code.claude.com/docs/en/memory
- https://agentskills.io/specification
