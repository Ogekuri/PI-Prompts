#!/usr/bin/env python3
"""
@brief Deterministic prompt composer and drift verifier for PI-Prompts.
@details Renders self-contained bundled prompts under `src/prompts/*.md` from
prompt blueprints under `scripts/prompts_src/*.md` and reusable partials under
`src/partials/*.md`, driven by centralized declarative workflow profiles, then
validates placeholder, placement, tab, and tool-whitelist rules.
Complexity: O(N * M) over N prompt blueprints and M partial directives.
@satisfies DES-022, DES-023, REQ-017, REQ-124, REQ-125, REQ-127
"""

from __future__ import annotations

import argparse
import re
import shlex
import sys
from pathlib import Path
from typing import NamedTuple

#: @brief Repository root resolved from this script's location.
_REPO_ROOT = Path(__file__).resolve().parents[1]

#: @brief Directory containing prompt composition blueprints.
_BLUEPRINTS_DIR = _REPO_ROOT / "scripts" / "prompts_src"

#: @brief Directory containing canonical reusable Markdown partials.
_PARTIALS_DIR = _REPO_ROOT / "src" / "partials"

#: @brief Directory containing generated self-contained bundled prompts.
_PROMPTS_DIR = _REPO_ROOT / "src" / "prompts"

#: @brief Exact allowlist of installation-time `%%...%%` placeholders.
#: @satisfies REQ-017
ALLOWED_PLACEHOLDERS = frozenset(
    {
        "%%ARGS%%",
        "%%COMMIT%%",
        "%%CONTEXT_FILES%%",
        "%%DOC_PATH%%",
        "%%GUIDELINES_FILES%%",
        "%%PIUSEREQVERSION%%",
        "%%PROMPT%%",
        "%%SRC_PATHS%%",
        "%%TEMPLATE_PATH%%",
        "%%TEST_PATH%%",
    }
)

#: @brief Placeholders that MUST NOT be wrapped in inline backticks.
#: @details `%%COMMIT%%` expands a multi-line instruction block; path list
#: placeholders already emit per-entry backticks in PI-useReq.
#: @satisfies DES-004, REQ-017, REQ-032
_FORBIDDEN_BACKTICKED_PLACEHOLDERS = (
    "%%COMMIT%%",
    "%%GUIDELINES_FILES%%",
    "%%SRC_PATHS%%",
    "%%TEST_PATH%%",
)

#: @brief Exact allowlist of real pi-usereq agentic tool names.
#: @satisfies REQ-125
ALLOWED_TOOLS = frozenset(
    {
        "req-search",
        "req-files-search",
        "req-summarize",
        "req-files-summarize",
        "req-compress",
        "req-files-compress",
        "req-tokens",
        "req-files-tokens",
        "req-references",
        "req-static-check",
        "req-files-static-check",
        "req-result-json-validator",
        "req-srs-lookup",
        "req-trace",
        "req-srs-lint",
        "req-test",
    }
)

#: @brief Slash command names that legitimately start with `req-` inside `/req-...`.
_SLASH_COMMANDS = frozenset(
    {
        "req-analyze",
        "req-change",
        "req-check",
        "req-cover",
        "req-create",
        "req-fix",
        "req-flowchart",
        "req-implement",
        "req-new",
        "req-readme",
        "req-recreate",
        "req-refactor",
        "req-references",
        "req-renumber",
        "req-workflow",
        "req-write",
    }
)

#: @brief Base JSON result fields common to all bundled workflows.
_BASE_RESULT_FIELDS: tuple[str, ...] = (
    "result",
    "summary",
    "outcome",
    "evidence",
    "assumptions",
    "next_workflow",
    "next_commands",
)

#: @brief Extended JSON result fields for code-mutating workflows.
_CODE_RESULT_FIELDS: tuple[str, ...] = (
    "result",
    "summary",
    "outcome",
    "requirement_delta",
    "design_delta",
    "implementation_delta",
    "verification_delta",
    "evidence",
    "assumptions",
    "next_workflow",
    "next_commands",
)

#: @brief Extended JSON result fields for `check.md`.
_CHECK_RESULT_FIELDS: tuple[str, ...] = (
    "result",
    "summary",
    "outcome",
    "implementation_delta",
    "evidence",
    "assumptions",
    "next_workflow",
    "next_commands",
)


class WorkflowProfile(NamedTuple):
    """
    @brief Declarative specification for one canonical PI-Prompts workflow.
    @details Centralizes prompt metadata, placeholder cardinality, declared tool
    order, write scope, JSON schema fields, allowed follow-ups, and composition
    presets so build, validation, and downstream manifests share one source of truth.
    @satisfies DES-023, REQ-017, REQ-125, REQ-127
    """

    name: str
    kind: str
    input_mode: str
    required_docs: tuple[str, ...]
    tools: tuple[str, ...]
    args_count: int
    commit_count: int
    writes: str
    result_fields: tuple[str, ...]
    allowed_next: tuple[str, ...]
    step_count: int
    lookup_rules: str
    toolkit_srs_trace: str | None
    audit_ledger: bool
    response_lang: str
    result_desc: str
    delta_fields: str

    @property
    def filename(self) -> str:
        """@brief Returns the prompt Markdown filename `<name>.md`."""
        return f"{self.name}.md"

    @property
    def rel_file(self) -> str:
        """@brief Returns the `src`-relative POSIX path `prompts/<name>.md`."""
        return f"prompts/{self.name}.md"

    @property
    def placeholders(self) -> dict[str, dict[str, int | str]]:
        """@brief Returns canonical placeholder cardinality and placement rules."""
        return {
            "ARGS": {"min": self.args_count, "max": self.args_count},
            "COMMIT": {"min": self.commit_count, "max": self.commit_count},
            "CONTEXT_FILES": {"min": 1, "max": 1, "section": "terminal"},
        }


#: @brief Authoritative declarative registry of all 15 PI-Prompts workflows.
#: @satisfies DES-023, REQ-001, REQ-016, REQ-127
WORKFLOW_PROFILES: dict[str, WorkflowProfile] = {
    profile.filename: profile
    for profile in (
        WorkflowProfile(
            name="analyze",
            kind="prompt",
            input_mode="required",
            required_docs=("REQUIREMENTS.md", "WORKFLOW.md", "REFERENCES.md"),
            tools=(
                "req-search",
                "req-files-search",
                "req-srs-lookup",
                "req-trace",
                "req-srs-lint",
                "req-result-json-validator",
            ),
            args_count=1,
            commit_count=0,
            writes="none",
            result_fields=_BASE_RESULT_FIELDS,
            allowed_next=(
                "/req-fix",
                "/req-new",
                "/req-change",
                "/req-implement",
                "/req-cover",
                "/req-refactor",
                "/req-readme",
                "/req-workflow",
                "/req-flowchart",
                "/req-recreate",
                "/req-renumber",
                "/req-write",
                "/req-create",
                "/req-check",
                "/req-references",
            ),
            step_count=3,
            lookup_rules="srs_code_trace",
            toolkit_srs_trace="with_srs_trace",
            audit_ledger=False,
            response_lang="user",
            result_desc="standard",
            delta_fields="none",
        ),
        WorkflowProfile(
            name="change",
            kind="prompt",
            input_mode="required",
            required_docs=("REQUIREMENTS.md", "WORKFLOW.md", "REFERENCES.md"),
            tools=(
                "req-search",
                "req-files-search",
                "req-srs-lookup",
                "req-trace",
                "req-srs-lint",
                "req-static-check",
                "req-test",
                "req-references",
                "req-result-json-validator",
            ),
            args_count=1,
            commit_count=1,
            writes="srs-code-and-docs",
            result_fields=_CODE_RESULT_FIELDS,
            allowed_next=("/req-cover", "/req-fix", "/req-readme", "/req-flowchart"),
            step_count=7,
            lookup_rules="srs_code_trace",
            toolkit_srs_trace="with_srs_trace",
            audit_ledger=True,
            response_lang="user",
            result_desc="standard",
            delta_fields="change_new",
        ),
        WorkflowProfile(
            name="check",
            kind="prompt",
            input_mode="optional",
            required_docs=("REQUIREMENTS.md", "WORKFLOW.md", "REFERENCES.md"),
            tools=(
                "req-search",
                "req-files-search",
                "req-srs-lookup",
                "req-trace",
                "req-srs-lint",
                "req-static-check",
                "req-result-json-validator",
            ),
            args_count=1,
            commit_count=0,
            writes="none",
            result_fields=_CHECK_RESULT_FIELDS,
            allowed_next=("/req-cover", "/req-fix", "/req-change"),
            step_count=2,
            lookup_rules="srs_code_trace",
            toolkit_srs_trace="with_srs_trace",
            audit_ledger=True,
            response_lang="user",
            result_desc="check",
            delta_fields="check",
        ),
        WorkflowProfile(
            name="cover",
            kind="prompt",
            input_mode="optional",
            required_docs=("REQUIREMENTS.md", "WORKFLOW.md", "REFERENCES.md"),
            tools=(
                "req-search",
                "req-files-search",
                "req-srs-lookup",
                "req-trace",
                "req-static-check",
                "req-test",
                "req-references",
                "req-result-json-validator",
            ),
            args_count=1,
            commit_count=1,
            writes="code-and-docs",
            result_fields=_CODE_RESULT_FIELDS,
            allowed_next=("/req-change", "/req-cover", "/req-fix"),
            step_count=6,
            lookup_rules="srs_code_trace",
            toolkit_srs_trace="with_srs_trace",
            audit_ledger=True,
            response_lang="user",
            result_desc="standard",
            delta_fields="fix_cover_implement_refactor",
        ),
        WorkflowProfile(
            name="create",
            kind="prompt",
            input_mode="none",
            required_docs=(),
            tools=(
                "req-search",
                "req-files-search",
                "req-srs-lookup",
                "req-srs-lint",
                "req-result-json-validator",
            ),
            args_count=0,
            commit_count=1,
            writes="srs-only",
            result_fields=_BASE_RESULT_FIELDS,
            allowed_next=(),
            step_count=4,
            lookup_rules="srs_code",
            toolkit_srs_trace=None,
            audit_ledger=False,
            response_lang="english",
            result_desc="standard",
            delta_fields="none",
        ),
        WorkflowProfile(
            name="fix",
            kind="prompt",
            input_mode="required",
            required_docs=("REQUIREMENTS.md", "WORKFLOW.md", "REFERENCES.md"),
            tools=(
                "req-search",
                "req-files-search",
                "req-srs-lookup",
                "req-trace",
                "req-static-check",
                "req-test",
                "req-references",
                "req-result-json-validator",
            ),
            args_count=1,
            commit_count=1,
            writes="code-and-docs",
            result_fields=_CODE_RESULT_FIELDS,
            allowed_next=("/req-change", "/req-fix", "/req-cover"),
            step_count=6,
            lookup_rules="srs_code_trace",
            toolkit_srs_trace="with_srs_trace",
            audit_ledger=True,
            response_lang="user",
            result_desc="standard",
            delta_fields="fix_cover_implement_refactor",
        ),
        WorkflowProfile(
            name="flowchart",
            kind="prompt",
            input_mode="none",
            required_docs=("REQUIREMENTS.md", "WORKFLOW.md", "REFERENCES.md"),
            tools=(
                "req-search",
                "req-files-search",
                "req-result-json-validator",
            ),
            args_count=0,
            commit_count=1,
            writes="flowchart-only",
            result_fields=_BASE_RESULT_FIELDS,
            allowed_next=(),
            step_count=4,
            lookup_rules="code_only",
            toolkit_srs_trace="none",
            audit_ledger=False,
            response_lang="english",
            result_desc="standard",
            delta_fields="none",
        ),
        WorkflowProfile(
            name="implement",
            kind="prompt",
            input_mode="optional",
            required_docs=("REQUIREMENTS.md",),
            tools=(
                "req-search",
                "req-files-search",
                "req-srs-lookup",
                "req-trace",
                "req-static-check",
                "req-test",
                "req-references",
                "req-result-json-validator",
            ),
            args_count=1,
            commit_count=1,
            writes="code-and-docs",
            result_fields=_CODE_RESULT_FIELDS,
            allowed_next=("/req-change", "/req-cover", "/req-fix", "/req-readme", "/req-flowchart"),
            step_count=7,
            lookup_rules="srs_code_trace",
            toolkit_srs_trace=None,
            audit_ledger=True,
            response_lang="user",
            result_desc="standard",
            delta_fields="fix_cover_implement_refactor",
        ),
        WorkflowProfile(
            name="new",
            kind="prompt",
            input_mode="required",
            required_docs=("REQUIREMENTS.md", "WORKFLOW.md", "REFERENCES.md"),
            tools=(
                "req-search",
                "req-files-search",
                "req-srs-lookup",
                "req-trace",
                "req-srs-lint",
                "req-static-check",
                "req-test",
                "req-references",
                "req-result-json-validator",
            ),
            args_count=1,
            commit_count=1,
            writes="srs-code-and-docs",
            result_fields=_CODE_RESULT_FIELDS,
            allowed_next=("/req-change", "/req-cover", "/req-fix", "/req-readme", "/req-flowchart"),
            step_count=7,
            lookup_rules="srs_code_trace",
            toolkit_srs_trace="with_srs_trace",
            audit_ledger=True,
            response_lang="user",
            result_desc="standard",
            delta_fields="change_new",
        ),
        WorkflowProfile(
            name="readme",
            kind="prompt",
            input_mode="optional",
            required_docs=("WORKFLOW.md", "REFERENCES.md"),
            tools=(
                "req-search",
                "req-files-search",
                "req-result-json-validator",
            ),
            args_count=1,
            commit_count=1,
            writes="readme-only",
            result_fields=_BASE_RESULT_FIELDS,
            allowed_next=(),
            step_count=4,
            lookup_rules="code_only",
            toolkit_srs_trace="none",
            audit_ledger=False,
            response_lang="user",
            result_desc="standard",
            delta_fields="none",
        ),
        WorkflowProfile(
            name="recreate",
            kind="prompt",
            input_mode="none",
            required_docs=("REQUIREMENTS.md",),
            tools=(
                "req-search",
                "req-files-search",
                "req-srs-lookup",
                "req-srs-lint",
                "req-result-json-validator",
            ),
            args_count=0,
            commit_count=1,
            writes="srs-only",
            result_fields=_BASE_RESULT_FIELDS,
            allowed_next=(),
            step_count=4,
            lookup_rules="srs_code",
            toolkit_srs_trace="with_srs_only",
            audit_ledger=False,
            response_lang="english",
            result_desc="standard",
            delta_fields="none",
        ),
        WorkflowProfile(
            name="refactor",
            kind="prompt",
            input_mode="required",
            required_docs=("REQUIREMENTS.md", "WORKFLOW.md", "REFERENCES.md"),
            tools=(
                "req-search",
                "req-files-search",
                "req-srs-lookup",
                "req-trace",
                "req-static-check",
                "req-test",
                "req-references",
                "req-result-json-validator",
            ),
            args_count=1,
            commit_count=1,
            writes="code-and-docs",
            result_fields=_CODE_RESULT_FIELDS,
            allowed_next=("/req-change", "/req-fix", "/req-cover"),
            step_count=6,
            lookup_rules="srs_code_trace",
            toolkit_srs_trace="with_srs_trace",
            audit_ledger=True,
            response_lang="user",
            result_desc="standard",
            delta_fields="fix_cover_implement_refactor",
        ),
        WorkflowProfile(
            name="renumber",
            kind="legacy",
            input_mode="none",
            required_docs=("REQUIREMENTS.md",),
            tools=(
                "req-srs-lookup",
                "req-srs-lint",
                "req-result-json-validator",
            ),
            args_count=0,
            commit_count=1,
            writes="srs-only",
            result_fields=_BASE_RESULT_FIELDS,
            allowed_next=("/req-refactor", "/req-cover"),
            step_count=4,
            lookup_rules="srs_only_renumber",
            toolkit_srs_trace=None,
            audit_ledger=False,
            response_lang="english",
            result_desc="standard",
            delta_fields="none",
        ),
        WorkflowProfile(
            name="workflow",
            kind="prompt",
            input_mode="none",
            required_docs=(),
            tools=(
                "req-search",
                "req-files-search",
                "req-result-json-validator",
            ),
            args_count=0,
            commit_count=1,
            writes="workflow-only",
            result_fields=_BASE_RESULT_FIELDS,
            allowed_next=(),
            step_count=4,
            lookup_rules="code_only",
            toolkit_srs_trace="none",
            audit_ledger=False,
            response_lang="english",
            result_desc="standard",
            delta_fields="none",
        ),
        WorkflowProfile(
            name="write",
            kind="prompt",
            input_mode="required",
            required_docs=(),
            tools=(
                "req-srs-lookup",
                "req-srs-lint",
                "req-result-json-validator",
            ),
            args_count=1,
            commit_count=1,
            writes="srs-only",
            result_fields=_BASE_RESULT_FIELDS,
            allowed_next=(),
            step_count=3,
            lookup_rules="srs_only_write",
            toolkit_srs_trace=None,
            audit_ledger=False,
            response_lang="user",
            result_desc="standard",
            delta_fields="none",
        ),
    )
}

#: @brief Exact canonical set of 15 bundled prompt filenames derived from profiles.
#: @satisfies DES-023, REQ-001, REQ-016
EXPECTED_PROMPT_NAMES = frozenset(WORKFLOW_PROFILES.keys())

#: @brief Regex matching standalone include directives in prompt blueprints.
_INCLUDE_RE = re.compile(r"^\{\{INCLUDE:\s*([a-z0-9_]+)(?:\s+(.*))?\}\}$")

#: @brief Regex matching any unresolved or leftover `{{...}}` template directive.
_UNRESOLVED_VAR_RE = re.compile(r"\{\{[^{}\r\n]+\}\}")

#: @brief Regex matching any `%%...%%` placeholder-like token (including malformed/lowercase).
_PLACEHOLDER_RE = re.compile(r"%%[^%\r\n\s]+%%")

#: @brief Regex matching backticked tool references (`req-...`), excluding `/req-...` slash commands.
_TOOL_TOKEN_RE = re.compile(r"`(req-[a-z0-9-]+)`")

#: @brief Regex matching bare or backticked tool-call invocations (`req-...(...)`), excluding `/req-...`.
_TOOL_CALL_RE = re.compile(r"(?<![/a-zA-Z0-9_-])(req-[a-z0-9-]+)\s*\(")

#: @brief Regex matching the Pre-Execution Tool Availability Check declaration line.
_PRE_EXEC_LINE_RE = re.compile(
    r"Before any workflow activity, verify from the session's declared tool list "
    r"\(without invoking mutating tools\) that (?P<tools>.+) are registered and accessible\."
)

#: @brief Named preset expansions for shared partial parameters.
_PRESETS: dict[str, dict[str, str]] = {
    "LOOKUP_RULES": {
        "srs_code_trace": (
            "- **CRITICAL**: Before any source search, analyze available context from `REQUIREMENTS.md`, `REFERENCES.md`, and `WORKFLOW.md`. Query `%%DOC_PATH%%/REQUIREMENTS.md` via `req-srs-lookup` first (IDs, ranges, prefix, section, regex, `include_next_ids: true`) before `ls` → `find` → `grep` → `read` → `bash`.\n"
            "- **CRITICAL**: For requirement-to-source-to-test traceability (coverage, `mode: \"uncovered\"`, `mode: \"orphans\"`, or `file` impact), run `req-trace` first; for other in-scope source searches use `req-search` → `ls` → `find` → `req-files-search` → `grep` → `read` → `bash`, stopping once evidence suffices."
        ),
        "srs_code": (
            "- **CRITICAL**: Before any source search, analyze available context from `REQUIREMENTS.md`, `REFERENCES.md`, and `WORKFLOW.md`. Query `%%DOC_PATH%%/REQUIREMENTS.md` via `req-srs-lookup` first before `ls` → `find` → `grep` → `read` → `bash`.\n"
            "- **CRITICAL**: For in-scope source searches, use `req-search` → `ls` → `find` → `req-files-search` → `grep` → `read` → `bash`, stopping once evidence suffices."
        ),
        "code_only": (
            "- **CRITICAL**: Before any source search, analyze available context from `REQUIREMENTS.md`, `REFERENCES.md`, and `WORKFLOW.md`. Limit disk lookups in those docs to missing info (`ls` → `find` → `grep` → `read` → `bash`).\n"
            "- **CRITICAL**: For in-scope source searches, use `req-search` → `ls` → `find` → `req-files-search` → `grep` → `read` → `bash`, stopping once evidence suffices."
        ),
        "srs_only_write": (
            "- **CRITICAL**: Query `%%DOC_PATH%%/REQUIREMENTS.md` via `req-srs-lookup` first (before `ls` → `find` → `grep` → `read` → `bash`) only for missing context; do NOT inspect repository source code, `WORKFLOW.md`, or `REFERENCES.md` in this source-free workflow."
        ),
        "srs_only_renumber": (
            "- **CRITICAL**: Query `%%DOC_PATH%%/REQUIREMENTS.md` via `req-srs-lookup` first when inspecting prefixes/IDs before `ls` → `find` → `grep` → `read` → `bash`; scan %%SRC_PATHS%% and %%TEST_PATH%% only for post-commit `@satisfies` traceability impact."
        ),
    },
    "TOOLKIT_SRS_TRACE": {
        "with_srs_trace": (
            "\n- **SRS & Traceability First:** Use `req-srs-lookup` for targeted `REQUIREMENTS.md` queries (`ids`, `prefix`, `section`, `query`, `include_next_ids`) and `req-trace` (`mode: \"summary\" | \"full\" | \"uncovered\" | \"orphans\"`, `ids`, `file`) for live `REQUIREMENTS.md` ↔ `@satisfies` ↔ tests traceability before reading files.\n"
        ),
        "with_srs_only": (
            "\n- **SRS Lookup First:** Use `req-srs-lookup` (`ids`, `prefix`, `section`, `query`, `include_next_ids`) for targeted `REQUIREMENTS.md` queries before falling back to `grep`/`read`.\n"
        ),
        "none": "\n",
    },
    "AUDIT_LEDGER_BLOCK": {
        "enabled": (
            "- **CRITICAL**: Before any requirement audit, enumerate all in-scope IDs and maintain an in-context ledger recording workflow and audit step, completed steps and their effects, scope/SRS version, each ID (`PENDING`, `OK`, or `FAIL`), evidence pointers, and next pending ID. `PENDING` means unexamined; never mark `OK` without evidence. Update after each bounded batch and continue autonomously until every ID has a verified outcome; context economy never reduces scope. Do not advance, stage, or commit while any ID is `PENDING`.\n"
            "- **CRITICAL**: If a limit/error interrupts auditing, emit the JSON with `result: \"error\"`, `\"ERROR: Requirement audit interrupted!\"`, concrete blocker, complete partial ledger, remaining IDs, and self-contained resume instruction (the final JSON is the transferable ledger; assume no session/worktree persistence). On resume, validate completed steps and their effects and continue at the recorded audit step (aborting if prior effects fail validation); compare scope/SRS texts, verify each prior evidence pointer against current files, check for additions that invalidate absence or architectural findings, re-mark affected/unverifiable entries `PENDING`, account for added/removed IDs, and finish all pending IDs. Without a usable ledger, audit from the beginning; retain the completed ledger in the final report.\n"
        ),
        "none": "",
    },
    "DELTA_FIELDS": {
        "change_new": (
            "  - `requirement_delta`: Patch-style requirement changes (`Before → After`) or required conflict table.\n"
            "  - `design_delta`: Impacted modules, interfaces, contracts, and data flows traced to `DES-*`/`REQ-*`, or `\"N/A — no architectural or interface change\"`.\n"
            "  - `implementation_delta`: Patch-oriented source/test changes traced to requirement IDs.\n"
            "  - `verification_delta`: Audited IDs, `req-static-check` summary, `req-test` verdict/command/failed counts and names (or N/A reason).\n"
        ),
        "fix_cover_implement_refactor": (
            "  - `requirement_delta`: Incompatible-requirements conflict table when applicable, or `\"N/A — requirements unchanged\"`.\n"
            "  - `design_delta`: Impacted modules, interfaces, contracts, and data flows traced to `DES-*`/`REQ-*`, or `\"N/A — no architectural or interface change\"`.\n"
            "  - `implementation_delta`: Patch-oriented source/test changes traced to requirement IDs.\n"
            "  - `verification_delta`: Audited IDs, `req-static-check` summary, `req-test` verdict/command/failed counts and names (or N/A reason).\n"
        ),
        "check": (
            "  - `implementation_delta`: Patch-oriented plan for `FAIL` requirements traced to IDs, or N/A when all pass.\n"
        ),
        "none": "",
    },
    "RESULT_DESC": {
        "check": (
            "Set to `\"ok\"` on success (including when all audited requirements are `OK` and `req-static-check` is clean) or `\"error\"` on failure or blockage."
        ),
        "standard": (
            "Set to `\"ok\"` on success or `\"error\"` on failure, blockage, or no-change termination."
        ),
    },
    "RESPONSE_LANG": {
        "user": "the user request language",
        "english": "English",
    },
    "RESUME_CLAUSE": {
        "auditing": ", except when resuming an audit via a validated ledger",
        "none": "",
    },
    "RESUME_START": {
        "auditing": " (or the recorded audit step when resuming)",
        "none": "",
    },
}


def validate_profile_registry(
    profiles: dict[str, WorkflowProfile] = WORKFLOW_PROFILES,
) -> None:
    """
    @brief Verifies internal self-consistency of the declarative workflow profile registry.
    @details Ensures every profile uses verified tools, valid kinds, non-negative
    placeholder counts, and valid allowedNext slash commands.
    @param profiles {dict[str, WorkflowProfile]} Profile map keyed by filename.
    @return {None} No return value.
    @throws ValueError If any profile violates registry invariants.
    @satisfies DES-023, REQ-125, REQ-127
    """
    for filename, profile in profiles.items():
        if filename != profile.filename:
            raise ValueError(
                f"Profile key mismatch: key={filename!r}, profile.filename={profile.filename!r}"
            )
        if profile.kind not in ("prompt", "legacy"):
            raise ValueError(f"{filename}: unsupported workflow kind {profile.kind!r}")
        unknown_tools = sorted(set(profile.tools) - ALLOWED_TOOLS)
        if unknown_tools:
            raise ValueError(f"{filename}: unknown tools in profile {unknown_tools}")
        if len(profile.tools) != len(set(profile.tools)):
            raise ValueError(f"{filename}: duplicate tool entries in profile")
        for cmd in profile.allowed_next:
            if not cmd.startswith("/") or cmd[1:] not in _SLASH_COMMANDS:
                raise ValueError(f"{filename}: unknown allowed_next slash command {cmd!r}")


def _parse_directive_args(raw_args: str) -> dict[str, str]:
    """
    @brief Parses `key="value"` tokens from a partial include directive.
    @details Uses `shlex.split` so quoted strings containing spaces or arrows
    preserve literal text without shell execution.
    @param raw_args {str} Raw argument tail after the partial name.
    @return {dict[str, str]} Mapping of upper-case variable names to values.
    @throws ValueError If any token is not of the form `KEY=VALUE`.
    @satisfies DES-023
    """
    params: dict[str, str] = {}
    if not raw_args.strip():
        return params
    for token in shlex.split(raw_args):
        if "=" not in token:
            raise ValueError(f"Malformed directive argument: {token!r}")
        key, value = token.split("=", 1)
        upper_key = key.upper()
        if upper_key in _PRESETS:
            if value not in _PRESETS[upper_key]:
                raise ValueError(
                    f"Unknown preset {value!r} for {upper_key}; "
                    f"expected one of {sorted(_PRESETS[upper_key])}"
                )
            params[upper_key] = _PRESETS[upper_key][value]
        else:
            params[upper_key] = value
    return params


def render_blueprint(
    blueprint_path: Path,
    partials_dir: Path = _PARTIALS_DIR,
) -> str:
    """
    @brief Renders one prompt blueprint into a self-contained Markdown string.
    @details Expands `{{INCLUDE: <name> ...}}` directives from `partials_dir`,
    normalizes trailing newlines, and validates placeholders, tabs, and tools.
    @param blueprint_path {Path} Path to the blueprint file under `scripts/prompts_src/`.
    @param partials_dir {Path} Directory containing partial Markdown files.
    @return {str} Deterministic rendered prompt Markdown text.
    @throws ValueError On missing partial, unresolved variable, or contract violation.
    @satisfies DES-022, DES-023, REQ-017, REQ-124, REQ-125
    """
    source_text = blueprint_path.read_text(encoding="utf-8")
    rendered_lines: list[str] = []
    for line in source_text.splitlines():
        match = _INCLUDE_RE.match(line)
        if match is None:
            rendered_lines.append(line)
            continue
        partial_name = match.group(1)
        raw_args = match.group(2) or ""
        partial_path = partials_dir / f"{partial_name}.md"
        if not partial_path.is_file():
            raise ValueError(f"Missing partial {partial_path} referenced by {blueprint_path.name}")
        params = _parse_directive_args(raw_args)
        partial_text = partial_path.read_text(encoding="utf-8")
        for key, value in params.items():
            partial_text = partial_text.replace(f"{{{{{key}}}}}", value)
        unresolved = _UNRESOLVED_VAR_RE.findall(partial_text)
        if unresolved:
            raise ValueError(
                f"Unresolved template variables {unresolved} in {partial_name}.md "
                f"for {blueprint_path.name}"
            )
        rendered_lines.append(partial_text.rstrip("\n"))

    rendered = "\n".join(rendered_lines).rstrip("\n") + "\n"
    validate_rendered_prompt(blueprint_path.name, rendered)
    return rendered


def _is_forbidden_tool_prohibition_line(line: str) -> bool:
    """
    @brief Identifies the REQ-100/REQ-101 forbidden-config prohibition clause.
    @details Exempts the canonical prohibition against modifying `~/.config/pi-usereq`
    to make `req-static-check` pass from declared-tool usage checks on prompts that
    do not invoke `req-static-check`.
    @param line {str} Single rendered prompt line.
    @return {bool} True when the line is the canonical REQ-100/REQ-101 prohibition clause.
    @satisfies REQ-100, REQ-101, REQ-127
    """
    return (
        "~/.config/pi-usereq" in line
        and "NEVER modify" in line
        and "`req-static-check`" in line
    )


def _validate_profile_constraints(profile: WorkflowProfile, content: str) -> None:
    """
    @brief Validates declarative workflow-profile invariants against rendered Markdown.
    @details Checks exact `%%ARGS%%`, `%%COMMIT%%`, and terminal `%%CONTEXT_FILES%%`
    cardinality/placement plus exact Pre-Execution tool declaration and body usage.
    @param profile {WorkflowProfile} Canonical profile for the prompt.
    @param content {str} Rendered Markdown content.
    @return {None} No return value.
    @throws ValueError If any profile constraint is violated.
    @satisfies DES-023, REQ-017, REQ-034, REQ-035, REQ-039, REQ-127
    """
    prompt_name = profile.filename
    args_count = content.count("%%ARGS%%")
    commit_count = content.count("%%COMMIT%%")
    context_count = content.count("%%CONTEXT_FILES%%")

    if args_count != profile.args_count:
        raise ValueError(
            f"{prompt_name}: expected %%ARGS%% count {profile.args_count}, found {args_count}"
        )
    if commit_count != profile.commit_count:
        raise ValueError(
            f"{prompt_name}: expected %%COMMIT%% count {profile.commit_count}, found {commit_count}"
        )
    if context_count != 1:
        raise ValueError(
            f"{prompt_name}: expected %%CONTEXT_FILES%% count 1, found {context_count}"
        )

    ctx_heading = "\n## Context Files\n"
    ctx_idx = content.rfind(ctx_heading)
    if ctx_idx == -1:
        raise ValueError(f"{prompt_name}: missing terminal `## Context Files` section")
    before_ctx = content[:ctx_idx]
    after_ctx = content[ctx_idx + len(ctx_heading) :]
    if "%%CONTEXT_FILES%%" in before_ctx:
        raise ValueError(
            f"{prompt_name}: %%CONTEXT_FILES%% appears outside terminal `## Context Files` section"
        )
    if re.search(r"^##\s+", after_ctx, re.MULTILINE):
        raise ValueError(f"{prompt_name}: `## Context Files` section is not terminal")
    if not content.rstrip("\n").endswith("%%CONTEXT_FILES%%"):
        raise ValueError(
            f"{prompt_name}: must end with %%CONTEXT_FILES%% in terminal `## Context Files` section"
        )

    pre_exec_match = _PRE_EXEC_LINE_RE.search(content)
    if pre_exec_match is None:
        raise ValueError(
            f"{prompt_name}: missing Pre-Execution Tool Availability Check declaration"
        )
    declared_order = tuple(_TOOL_TOKEN_RE.findall(pre_exec_match.group("tools")))
    if declared_order != profile.tools:
        raise ValueError(
            f"{prompt_name}: declared tools {declared_order} do not match profile tools "
            f"{profile.tools}"
        )
    declared_tools = set(declared_order)
    for line in content.splitlines():
        if _is_forbidden_tool_prohibition_line(line):
            continue
        line_tools = set(_TOOL_TOKEN_RE.findall(line)) | set(_TOOL_CALL_RE.findall(line))
        undeclared = sorted(line_tools - declared_tools)
        if undeclared:
            raise ValueError(
                f"{prompt_name}: tool(s) {undeclared} used in prompt body but not "
                f"declared in Pre-Execution Tool Availability Check ({sorted(declared_tools)})"
            )


def validate_rendered_prompt(prompt_name: str, content: str) -> None:
    """
    @brief Validates formatting, placeholder, placement, and tool invariants on rendered output.
    @details Checks universal formatting/placeholder/tool invariants on all inputs,
    and additionally enforces declarative `WORKFLOW_PROFILES` constraints on every
    canonical prompt filename.
    Complexity: O(N) over content length N.
    @param prompt_name {str} Prompt filename for error diagnostics.
    @param content {str} Rendered Markdown content.
    @return {None} No return value.
    @throws ValueError If any static prompt invariant is violated.
    @satisfies DES-004, REQ-017, REQ-032, REQ-034, REQ-035, REQ-039, REQ-124, REQ-125, REQ-127
    """
    if "\r" in content:
        raise ValueError(f"{prompt_name}: contains forbidden CR/CRLF line ending")
    unresolved = _UNRESOLVED_VAR_RE.findall(content)
    if unresolved:
        raise ValueError(f"{prompt_name}: unresolved or leftover template directive {unresolved}")
    if "\t" in content:
        raise ValueError(f"{prompt_name}: contains forbidden TAB character")
    placeholders = set(_PLACEHOLDER_RE.findall(content))
    unknown_placeholders = sorted(placeholders - ALLOWED_PLACEHOLDERS)
    if unknown_placeholders:
        raise ValueError(
            f"{prompt_name}: malformed or unknown placeholders {unknown_placeholders}"
        )
    if content.count("%%ARGS%%") > 1:
        raise ValueError(f"{prompt_name}: contains more than one %%ARGS%% placeholder")
    if content.count("%%COMMIT%%") > 1:
        raise ValueError(f"{prompt_name}: contains more than one %%COMMIT%% placeholder")
    if content.count("%%CONTEXT_FILES%%") > 1:
        raise ValueError(f"{prompt_name}: contains more than one %%CONTEXT_FILES%% placeholder")
    for token in _FORBIDDEN_BACKTICKED_PLACEHOLDERS:
        if f"`{token}`" in content:
            raise ValueError(
                f"{prompt_name}: forbidden inline backticked placeholder `{token}`"
            )
    if "git-status" in content:
        raise ValueError(f"{prompt_name}: forbidden reference to nonexistent tool git-status")
    if re.search(r"\breq\s+--[a-z]", content):
        raise ValueError(f"{prompt_name}: forbidden legacy CLI parameter 'req --...'")

    for match in _TOOL_TOKEN_RE.finditer(content):
        token = match.group(1)
        if token not in ALLOWED_TOOLS:
            raise ValueError(
                f"{prompt_name}: unverified tool token `{token}` "
                "(workflow slash commands must use `/req-...`)"
            )
    for match in _TOOL_CALL_RE.finditer(content):
        token = match.group(1)
        if token not in ALLOWED_TOOLS:
            raise ValueError(f"{prompt_name}: unverified tool invocation `{token}(...)`")

    profile = WORKFLOW_PROFILES.get(prompt_name)
    if profile is not None:
        _validate_profile_constraints(profile, content)


def collect_blueprints(blueprints_dir: Path = _BLUEPRINTS_DIR) -> list[Path]:
    """
    @brief Lists all prompt blueprint files in deterministic sorted order.
    @param blueprints_dir {Path} Blueprint source directory.
    @return {list[Path]} Sorted list of `.md` blueprint paths.
    @satisfies DES-023
    """
    return sorted(blueprints_dir.glob("*.md"))


def _resolve_expected_prompts(
    blueprints_dir: Path,
    expected_prompts: frozenset[str] | None,
) -> frozenset[str] | None:
    """
    @brief Resolves the canonical prompt inventory set for build/check runs.
    @param blueprints_dir {Path} Blueprint directory under inspection.
    @param expected_prompts {frozenset[str] | None} Explicit override or None.
    @return {frozenset[str] | None} Expected prompt filenames when inventory check applies.
    @satisfies DES-023
    """
    if expected_prompts is not None:
        return expected_prompts
    if blueprints_dir.resolve() == _BLUEPRINTS_DIR.resolve():
        return EXPECTED_PROMPT_NAMES
    return None


def build_all(
    blueprints_dir: Path = _BLUEPRINTS_DIR,
    partials_dir: Path = _PARTIALS_DIR,
    prompts_dir: Path = _PROMPTS_DIR,
    expected_prompts: frozenset[str] | None = None,
) -> list[Path]:
    """
    @brief Renders and writes every bundled prompt file deterministically.
    @param blueprints_dir {Path} Blueprint source directory.
    @param partials_dir {Path} Partial blocks directory.
    @param prompts_dir {Path} Output directory for generated prompts.
    @param expected_prompts {frozenset[str] | None} Optional exact inventory to enforce.
    @return {list[Path]} Paths of written prompt files.
    @throws ValueError If no blueprints exist, inventory mismatches, or rendering fails validation.
    @satisfies DES-023
    """
    validate_profile_registry()
    blueprints = collect_blueprints(blueprints_dir)
    if not blueprints:
        raise ValueError(f"No prompt blueprints found in {blueprints_dir}")
    inventory = _resolve_expected_prompts(blueprints_dir, expected_prompts)
    if inventory is not None:
        blueprint_names = {path.name for path in blueprints}
        missing = sorted(inventory - blueprint_names)
        unexpected = sorted(blueprint_names - inventory)
        if missing:
            raise ValueError(f"Missing expected prompt blueprint(s): {missing}")
        if unexpected:
            raise ValueError(f"Unexpected prompt blueprint(s): {unexpected}")
    prompts_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for blueprint in blueprints:
        rendered = render_blueprint(blueprint, partials_dir=partials_dir)
        target = prompts_dir / blueprint.name
        target.write_bytes(rendered.encode("utf-8"))
        written.append(target)
    return written


def check_all(
    blueprints_dir: Path = _BLUEPRINTS_DIR,
    partials_dir: Path = _PARTIALS_DIR,
    prompts_dir: Path = _PROMPTS_DIR,
    expected_prompts: frozenset[str] | None = None,
) -> list[str]:
    """
    @brief Verifies every generated prompt matches its blueprint + partials byte-for-byte.
    @details Enforces exact expected inventory when applicable, detects missing
    prompts, raw-byte/CRLF drift, and orphaned prompt files lacking a blueprint.
    @param blueprints_dir {Path} Blueprint source directory.
    @param partials_dir {Path} Partial blocks directory.
    @param prompts_dir {Path} Output directory containing generated prompts.
    @param expected_prompts {frozenset[str] | None} Optional exact inventory to enforce.
    @return {list[str]} List of drift diagnostic messages (empty when clean).
    @satisfies DES-023
    """
    validate_profile_registry()
    blueprints = collect_blueprints(blueprints_dir)
    if not blueprints:
        return [f"No prompt blueprints found in {blueprints_dir}"]
    blueprint_names = {path.name for path in blueprints}
    existing_names = {path.name for path in sorted(prompts_dir.glob("*.md"))}
    drifts: list[str] = []
    inventory = _resolve_expected_prompts(blueprints_dir, expected_prompts)
    if inventory is not None:
        for missing_bp in sorted(inventory - blueprint_names):
            drifts.append(f"Missing expected prompt blueprint: {blueprints_dir / missing_bp}")
        for unexpected_bp in sorted(blueprint_names - inventory):
            drifts.append(
                f"Unexpected prompt blueprint outside inventory: {blueprints_dir / unexpected_bp}"
            )
    for extra in sorted(existing_names - blueprint_names):
        drifts.append(f"Orphan prompt without blueprint: {prompts_dir / extra}")
    for blueprint in blueprints:
        expected = render_blueprint(blueprint, partials_dir=partials_dir)
        target = prompts_dir / blueprint.name
        if not target.is_file():
            drifts.append(f"Missing generated prompt: {target}")
            continue
        actual_bytes = target.read_bytes()
        expected_bytes = expected.encode("utf-8")
        if actual_bytes != expected_bytes:
            if actual_bytes.replace(b"\r\n", b"\n") == expected_bytes:
                drifts.append(
                    f"CRLF line-ending drift detected in {target}; "
                    "run scripts/build_prompts.py --build"
                )
            else:
                drifts.append(
                    f"Drift detected in {target}; run scripts/build_prompts.py --build"
                )
    return drifts


def main(argv: list[str] | None = None) -> int:
    """
    @brief CLI entrypoint supporting `--build` and `--check` modes.
    @param argv {list[str] | None} Optional CLI arguments (defaults to `sys.argv[1:]`).
    @return {int} Exit code 0 on success, 1 on drift or validation error.
    @satisfies DES-023
    """
    parser = argparse.ArgumentParser(
        description="Build or verify PI-Prompts self-contained Markdown prompts."
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--build",
        action="store_true",
        help="Generate all src/prompts/*.md files from blueprints and partials.",
    )
    mode.add_argument(
        "--check",
        action="store_true",
        help="Verify src/prompts/*.md files match blueprints and partials with zero drift.",
    )
    args = parser.parse_args(argv)

    try:
        if args.check:
            drifts = check_all()
            if drifts:
                for message in drifts:
                    print(f"ERROR: {message}", file=sys.stderr)
                return 1
            print(f"OK: {len(collect_blueprints())} prompts verified with zero drift.")
            return 0
        written = build_all()
        print(f"OK: built {len(written)} prompts into {_PROMPTS_DIR}.")
        return 0
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
