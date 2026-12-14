## Iteration and Context Economy
- **CRITICAL**: Minimize iterations by batching independent reads, searches, and edits into parallel tool calls whenever no dependency forces sequencing.
- **CRITICAL**: MUST reuse files injected under `## Context Files` and prior tool results without re-fetching, except for targeted lookups below.
- **CRITICAL**: MUST NOT restate requirement text, prior tool output, or unchanged files; cite by path, symbol, and line range, quoting only minimal changed snippets.
- **CRITICAL**: Emit only content required by the active Step, a requirement ID, or explicit user-request text; omit narration, filler, and speculation.
{{LOOKUP_RULES}}
- **CRITICAL**: Gather all evidence a Step needs before producing its output; pause only when a Step depends on a tool response, otherwise proceed autonomously.
- **CRITICAL**: Apply these rules to organize and sequence all work in `## Steps`.
