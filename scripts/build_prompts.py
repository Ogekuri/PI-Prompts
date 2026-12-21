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
import hashlib
import json
import re
import shlex
import sys
from pathlib import Path
from typing import Any, NamedTuple

#: @brief Repository root resolved from this script's location.
_REPO_ROOT = Path(__file__).resolve().parents[1]

#: @brief Directory containing prompt composition blueprints.
_BLUEPRINTS_DIR = _REPO_ROOT / "scripts" / "prompts_src"

#: @brief Directory containing canonical reusable Markdown partials.
_PARTIALS_DIR = _REPO_ROOT / "src" / "partials"

#: @brief Directory containing generated self-contained bundled prompts.
_PROMPTS_DIR = _REPO_ROOT / "src" / "prompts"

#: @brief Root `src/` directory containing bundled release assets.
_SRC_DIR = _REPO_ROOT / "src"

#: @brief Canonical path for the generated root contract manifest.
_CONTRACT_PATH = _REPO_ROOT / "pi-prompts-contract.json"

#: @brief Contract manifest schema version (frozen v1).
CONTRACT_SCHEMA_VERSION = 1

#: @brief Minimum compatible PI-useReq SemVer for this contract bundle.
CONTRACT_MIN_PI_USEREQ = "0.113.0"

#: @brief Active cross-repository capabilities declared by this prompt bundle.
CONTRACT_CAPABILITIES: tuple[str, ...] = (
    "core@1",
    "result@1",
    "verification@1",
    "host-commit@1",
)

#: @brief Maximum character budget for any single rendered prompt (DES-024).
MAX_PROMPT_CHARS = 40_000

#: @brief Valid capability identifiers recognized by contract schema v1.
_ALLOWED_CAPABILITIES = frozenset(
    {
        "core@1",
        "result@1",
        "verification@1",
        "host-commit@1",
    }
)

#: @brief Mapping of published `src/` subdirectories to manifest file roles.
_PUBLISHED_ASSET_DIRS: tuple[tuple[str, str], ...] = (
    ("instructions", "instruction"),
    ("prompts", "prompt"),
    ("templates", "template"),
)

#: @brief Allowed `writes` scope categories in contract schema v1.
_ALLOWED_WRITES = frozenset(
    {
        "none",
        "srs-only",
        "docs-only",
        "code-and-docs",
        "srs-code-and-docs",
        "readme-only",
        "flowchart-only",
        "workflow-only",
    }
)

#: @brief Allowed `input` modes in contract schema v1.
_ALLOWED_INPUT_MODES = frozenset({"required", "optional", "none"})

#: @brief Regex matching strict stable SemVer (`X.Y.Z` without `v` prefix).
_SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+$")

#: @brief Regex matching lowercase 64-hex SHA-256 digest.
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")

#: @brief Regex extracting YAML front-matter `version` from a prompt file.
_FRONTMATTER_VERSION_RE = re.compile(
    r'\A---\n(?:[^\n]*\n)*?version:\s*"(\d+\.\d+\.\d+)"\n'
)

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
        "req-verification",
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

#: @brief Base JSON result fields common to read-only non-delta workflows.
_BASE_READONLY_RESULT_FIELDS: tuple[str, ...] = (
    "result",
    "summary",
    "outcome",
    "evidence",
    "assumptions",
    "next_workflow",
    "next_commands",
)

#: @brief Base JSON result fields for mutating non-delta workflows under `host-commit@1`.
_BASE_MUTATING_RESULT_FIELDS: tuple[str, ...] = (
    "result",
    "summary",
    "outcome",
    "evidence",
    "assumptions",
    "next_workflow",
    "next_commands",
    "commit_message",
)

#: @brief Extended JSON result fields for code-mutating workflows under `host-commit@1`.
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
    "commit_message",
)

#: @brief Extended JSON result fields for `check.md` (read-only).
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
            result_fields=_BASE_READONLY_RESULT_FIELDS,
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
                "req-verification",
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
                "req-verification",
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
                "req-verification",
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
            result_desc="cover",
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
            result_fields=_BASE_MUTATING_RESULT_FIELDS,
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
                "req-verification",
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
            result_fields=_BASE_MUTATING_RESULT_FIELDS,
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
                "req-verification",
                "req-result-json-validator",
            ),
            args_count=1,
            commit_count=1,
            writes="code-and-docs",
            result_fields=_CODE_RESULT_FIELDS,
            allowed_next=("/req-change", "/req-cover", "/req-fix", "/req-readme", "/req-flowchart"),
            step_count=7,
            lookup_rules="srs_code_trace",
            toolkit_srs_trace="with_srs_trace",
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
                "req-verification",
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
            result_fields=_BASE_MUTATING_RESULT_FIELDS,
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
            result_fields=_BASE_MUTATING_RESULT_FIELDS,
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
                "req-verification",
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
            result_fields=_BASE_MUTATING_RESULT_FIELDS,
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
            result_fields=_BASE_MUTATING_RESULT_FIELDS,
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
            result_fields=_BASE_MUTATING_RESULT_FIELDS,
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
            "- **CRITICAL**: Use session-scoped `req-verification` (`verification@1`, 2 actions only, no manual `auditId` or `revision` parameters) for every requirement audit: call `req-verification({ \"action\": \"status\" })` to auto-initialize/resume the in-scope ID list and auto-invalidate stale verdicts after edits, inspect `next_pending_ids`, `stale_ids`, `tool_gates`, and `blockers`, then record verified batches via `req-verification({ \"action\": \"record\", \"items\": [{ \"id\": \"<ID>\", \"status\": \"OK\" | \"FAIL\", \"evidence\": \"<pointer-or-proof>\" }] })`. `PENDING` means unexamined; never mark `OK` without evidence. Continue autonomously in bounded batches until `pending_count == 0`; context economy never reduces scope. Do not advance, update docs, or deliver while any ID is `PENDING` or `FAIL` or tool gates fail.\n"
            "- **CRITICAL**: If a limit/error interrupts auditing (or if durable storage is unavailable), emit JSON with `result: \"error\"`, `\"ERROR: Requirement audit interrupted!\"`, concrete blocker, partial ledger counts (`ok_count`, `fail_count`, `pending_count`), remaining IDs, and a self-contained resume instruction. On resume, validate completed steps and their effects, call `req-verification({ \"action\": \"status\" })` (which auto-invalidates stale verdicts), re-verify all `PENDING` or `stale_ids`, and finish all remaining IDs; without usable state, audit from the beginning.\n"
        ),
        "none": "",
    },
    "DELTA_FIELDS": {
        "change_new": (
            "  - `requirement_delta`: Patch-style requirement changes (`Before → After`) or required conflict table.\n"
            "  - `design_delta`: Impacted modules, interfaces, contracts, and data flows traced to `DES-*`/`REQ-*`, or `\"N/A — no architectural or interface change\"`.\n"
            "  - `implementation_delta`: Patch-oriented source/test changes traced to requirement IDs.\n"
            "  - `verification_delta`: Audited IDs (`req-verification` counts), `req-static-check` summary, `req-test` verdict/command/failed counts and names (or N/A reason).\n"
        ),
        "fix_cover_implement_refactor": (
            "  - `requirement_delta`: Incompatible-requirements conflict table when applicable, or `\"N/A — requirements unchanged\"`.\n"
            "  - `design_delta`: Impacted modules, interfaces, contracts, and data flows traced to `DES-*`/`REQ-*`, or `\"N/A — no architectural or interface change\"`.\n"
            "  - `implementation_delta`: Patch-oriented source/test changes traced to requirement IDs.\n"
            "  - `verification_delta`: Audited IDs (`req-verification` counts), `req-static-check` summary, `req-test` verdict/command/failed counts and names (or N/A reason).\n"
        ),
        "check": (
            "  - `implementation_delta`: Patch-oriented plan for `FAIL` requirements traced to IDs, or N/A when all pass.\n"
        ),
        "none": "",
    },
    "RESULT_DESC": {
        "check": (
            "Set to `\"ok\"` ONLY when 100% of audited requirements are `OK`, `req-srs-lint` passes, and `req-static-check` passes (or is `N/A` on `NO_SOURCE_CODE_DETECTED`); set to `\"error\"` on any violation, lint `FAIL`, `INCOMPLETE` static-check, or blockage."
        ),
        "cover": (
            "Set to `\"ok\"` on successful coverage delivery OR when full `req-verification` evidence confirms all requirements are already covered (`\"All requirements are already covered. No changes needed.\"` with `next_commands: []`); set to `\"error\"` on failure, blockage, or unverified empty diff."
        ),
        "standard": (
            "Set to `\"ok\"` on success or `\"error\"` on failure, blockage, or unverified no-change termination."
        ),
    },
    "COMMIT_FIELD": {
        "mutating": (
            "  - `commit_message` (optional; required when delivering verified changes under `host-commit@1`): Single-line `\"<TYPE>(<COMPONENT>)<BREAKING>: <DESCRIPTION> [useReq]\"` string (optional body `<= 10` lines, no AI attribution); omit when no changes are delivered.\n"
        ),
        "readonly": "",
    },
    "JSON_EXAMPLES": {
        "base_readonly": (
            "```json\n"
            "{\"result\":\"ok\",\"summary\":\"Completed read-only analysis.\",\"outcome\":\"Identified 1 defect in src/app.py.\",\"evidence\":\"src/app.py#run (L10-L24)\",\"assumptions\":\"None.\",\"next_workflow\":\"Run /req-fix to resolve the defect.\",\"next_commands\":[{\"command\":\"/req-fix\",\"text\":\"Fix defect in src/app.py#run (L10-L24) violating REQ-001.\"}]}\n"
            "```\n"
            "```json\n"
            "{\"result\":\"error\",\"summary\":\"Blocked due to missing required tool.\",\"outcome\":\"ERROR: Required tools are not registered or accessible!\",\"evidence\":\"Declared tool list missing req-trace.\",\"assumptions\":\"None.\",\"next_workflow\":\"No next action required until tools are registered.\",\"next_commands\":[]}\n"
            "```"
        ),
        "base_mutating": (
            "```json\n"
            "{\"result\":\"ok\",\"summary\":\"Updated target document cleanly.\",\"outcome\":\"Document validated and ready for host delivery.\",\"evidence\":\"usereq/docs/REQUIREMENTS.md (L1-L40)\",\"assumptions\":\"None.\",\"next_workflow\":\"No next action required.\",\"next_commands\":[],\"commit_message\":\"docs(srs): update specification document [useReq]\"}\n"
            "```\n"
            "```json\n"
            "{\"result\":\"error\",\"summary\":\"Blocked by validation failure.\",\"outcome\":\"ERROR: Required tools are not registered or accessible!\",\"evidence\":\"Validation error details.\",\"assumptions\":\"None.\",\"next_workflow\":\"No next action required.\",\"next_commands\":[]}\n"
            "```"
        ),
        "check": (
            "```json\n"
            "{\"result\":\"ok\",\"summary\":\"All requirements verified OK.\",\"outcome\":\"All requirements are already covered. No changes needed.\",\"implementation_delta\":\"N/A — all requirements pass.\",\"evidence\":\"req-verification: 10/10 OK; req-srs-lint: OK; req-static-check: PASS.\",\"assumptions\":\"None.\",\"next_workflow\":\"No next action required.\",\"next_commands\":[]}\n"
            "```\n"
            "```json\n"
            "{\"result\":\"error\",\"summary\":\"Compliance check found 1 FAIL requirement.\",\"outcome\":\"REQ-002 failed compliance audit.\",\"implementation_delta\":\"Update src/app.py#check (L12-L20) to satisfy REQ-002.\",\"evidence\":\"req-verification: 9/10 OK, 1 FAIL (REQ-002).\",\"assumptions\":\"None.\",\"next_workflow\":\"Run /req-fix for REQ-002.\",\"next_commands\":[{\"command\":\"/req-fix\",\"text\":\"Fix REQ-002 violation in src/app.py#check (L12-L20).\"}]}\n"
            "```"
        ),
        "code_mutating": (
            "```json\n"
            "{\"result\":\"ok\",\"summary\":\"Implemented and verified scoped changes.\",\"outcome\":\"All in-scope requirements verified OK and ready for host delivery.\",\"requirement_delta\":\"N/A — requirements unchanged\",\"design_delta\":\"N/A — no architectural or interface change\",\"implementation_delta\":\"Updated src/app.py#run (REQ-001) and tests/test_app.py.\",\"verification_delta\":\"req-verification: 2/2 OK; req-static-check: PASS; req-test: PASS.\",\"evidence\":\"src/app.py#run (L10-L24); tests/test_app.py (L5-L18)\",\"assumptions\":\"None.\",\"next_workflow\":\"No next action required.\",\"next_commands\":[],\"commit_message\":\"fix(app): restore REQ-001 behavior [useReq]\"}\n"
            "```\n"
            "```json\n"
            "{\"result\":\"error\",\"summary\":\"Blocked by static-check INCOMPLETE.\",\"outcome\":\"ERROR: Request failed due to inability to complete static analysis!\",\"requirement_delta\":\"N/A\",\"design_delta\":\"N/A\",\"implementation_delta\":\"No changes delivered.\",\"verification_delta\":\"req-static-check: INCOMPLETE (missing checker).\",\"evidence\":\"req-static-check output: INCOMPLETE.\",\"assumptions\":\"None.\",\"next_workflow\":\"No next action required until static-check completes.\",\"next_commands\":[]}\n"
            "```"
        ),
    },
    "RESPONSE_LANG": {
        "user": "the user request language",
        "english": "English",
    },
    "RESUME_CLAUSE": {
        "auditing": ", except when resuming an audit via `req-verification`",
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
    if len(content) > MAX_PROMPT_CHARS:
        raise ValueError(
            f"{prompt_name}: rendered length {len(content)} exceeds per-prompt budget {MAX_PROMPT_CHARS}"
        )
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


def _extract_prompt_version(prompts_dir: Path) -> str:
    """
    @brief Extracts and verifies the single uniform SemVer across all bundled prompts.
    @param prompts_dir {Path} Directory containing bundled `*.md` prompt files.
    @return {str} Uniform stable SemVer (`X.Y.Z`).
    @throws ValueError If any prompt lacks valid front-matter version or versions diverge.
    @satisfies DES-025, REQ-134
    """
    versions: set[str] = set()
    prompt_files = sorted(prompts_dir.glob("*.md"))
    if not prompt_files:
        raise ValueError(f"No prompt files found in {prompts_dir}")
    for prompt_file in prompt_files:
        text = prompt_file.read_text(encoding="utf-8")
        match = _FRONTMATTER_VERSION_RE.match(text)
        if match is None:
            raise ValueError(f"{prompt_file.name}: missing valid SemVer front-matter version")
        versions.add(match.group(1))
    if len(versions) != 1:
        raise ValueError(f"Inconsistent prompt front-matter versions: {sorted(versions)}")
    return next(iter(versions))


def _sha256_file(path: Path) -> str:
    """
    @brief Computes lowercase hex SHA-256 digest of a file's raw bytes.
    @param path {Path} File path to hash.
    @return {str} 64-character lowercase hexadecimal SHA-256 digest.
    @satisfies REQ-135
    """
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _collect_published_assets(src_dir: Path) -> list[dict[str, str]]:
    """
    @brief Scans published asset directories (`instructions`, `prompts`, `templates`) deterministically.
    @details Rejects symlinks and excludes `partials/`, `scripts/`, and any root files.
    @param src_dir {Path} Source directory containing published asset folders.
    @return {list[dict[str, str]]} Lexicographically sorted list of `{path, role, sha256}` dicts.
    @throws ValueError If a required asset directory is missing or contains a symlink.
    @satisfies DES-025, REQ-135, REQ-137
    """
    src_resolved = src_dir.resolve()
    entries: list[dict[str, str]] = []
    for subdir_name, role in _PUBLISHED_ASSET_DIRS:
        subdir = src_dir / subdir_name
        if subdir.is_symlink():
            raise ValueError(f"Symlink asset directory forbidden: {subdir}")
        if not subdir.is_dir():
            raise ValueError(f"Missing published asset directory: {subdir}")
        for item in sorted(subdir.rglob("*")):
            if item.is_symlink():
                raise ValueError(f"Symlink asset forbidden: {item}")
            if item.is_dir():
                continue
            if not item.is_file():
                raise ValueError(f"Non-regular asset file forbidden: {item}")
            resolved_item = item.resolve()
            try:
                resolved_item.relative_to(src_resolved)
            except ValueError as exc:
                raise ValueError(f"Asset escapes source directory: {item}") from exc
            rel_posix = item.relative_to(src_dir).as_posix()
            entries.append(
                {
                    "path": rel_posix,
                    "role": role,
                    "sha256": _sha256_file(item),
                }
            )
    entries.sort(key=lambda entry: entry["path"])
    return entries


def build_contract_manifest(
    src_dir: Path = _SRC_DIR,
    min_pi_usereq: str = CONTRACT_MIN_PI_USEREQ,
    capabilities: tuple[str, ...] = CONTRACT_CAPABILITIES,
) -> dict[str, Any]:
    """
    @brief Builds the deterministic v1 `pi-prompts-contract.json` manifest dictionary.
    @details Derives `promptVersion` from bundled prompt front matter, hashes all
    published `prompts/`, `instructions/`, and `templates/` regular files, and
    serializes all 15 centralized `WORKFLOW_PROFILES` in deterministic sorted order.
    @param src_dir {Path} Source directory containing `prompts/`, `instructions/`, `templates/`.
    @param min_pi_usereq {str} Minimum compatible PI-useReq SemVer.
    @param capabilities {tuple[str, ...]} Declared cross-repository capability tokens.
    @return {dict[str, Any]} Complete v1 contract manifest object.
    @throws ValueError If registry or asset invariants fail.
    @satisfies DES-025, REQ-133, REQ-134, REQ-135, REQ-136
    """
    validate_profile_registry()
    if not _SEMVER_RE.match(min_pi_usereq):
        raise ValueError(f"Invalid minPiUseReq SemVer: {min_pi_usereq!r}")
    prompt_version = _extract_prompt_version(src_dir / "prompts")
    files = _collect_published_assets(src_dir)
    workflows: list[dict[str, Any]] = []
    for profile in sorted(WORKFLOW_PROFILES.values(), key=lambda p: p.name):
        workflows.append(
            {
                "name": profile.name,
                "kind": profile.kind,
                "file": profile.rel_file,
                "input": profile.input_mode,
                "requiredDocs": list(profile.required_docs),
                "tools": list(profile.tools),
                "placeholders": profile.placeholders,
                "writes": profile.writes,
                "resultFields": list(profile.result_fields),
                "allowedNext": list(profile.allowed_next),
            }
        )
    return {
        "schemaVersion": CONTRACT_SCHEMA_VERSION,
        "promptVersion": prompt_version,
        "minPiUseReq": min_pi_usereq,
        "capabilities": list(capabilities),
        "files": files,
        "workflows": workflows,
    }


def write_contract_manifest(
    manifest_path: Path = _CONTRACT_PATH,
    src_dir: Path = _SRC_DIR,
    min_pi_usereq: str = CONTRACT_MIN_PI_USEREQ,
    capabilities: tuple[str, ...] = CONTRACT_CAPABILITIES,
) -> Path:
    """
    @brief Writes the deterministic formatted `pi-prompts-contract.json` manifest to disk.
    @param manifest_path {Path} Target output path for `pi-prompts-contract.json`.
    @param src_dir {Path} Source directory containing published assets.
    @param min_pi_usereq {str} Minimum compatible PI-useReq SemVer.
    @param capabilities {tuple[str, ...]} Declared capability tokens.
    @return {Path} Written manifest path.
    @satisfies DES-025, REQ-133, REQ-134
    """
    manifest = build_contract_manifest(
        src_dir=src_dir,
        min_pi_usereq=min_pi_usereq,
        capabilities=capabilities,
    )
    serialized = json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"
    manifest_path.write_bytes(serialized.encode("utf-8"))
    return manifest_path


def _has_symlink_component(root: Path, rel_parts: tuple[str, ...]) -> bool:
    """
    @brief Checks whether any path component under `root` is a symbolic link.
    @param root {Path} Base directory path.
    @param rel_parts {tuple[str, ...]} Relative POSIX path segments.
    @return {bool} True if any traversed path segment is a symlink.
    @satisfies REQ-137
    """
    current = root
    for part in rel_parts:
        current = current / part
        if current.is_symlink():
            return True
    return False


def validate_contract(
    manifest_path: Path = _CONTRACT_PATH,
    src_dir: Path = _SRC_DIR,
) -> list[str]:
    """
    @brief Validates a `pi-prompts-contract.json` manifest offline against disk assets and profiles.
    @details Verifies schema version, SemVer formatting, capability allowlist,
    exact sorted regular file inventory under `prompts/`, `instructions/`, and
    `templates/` (rejecting symlinks, path traversal, extra/missing files, and
    SHA-256 drift), front-matter version alignment, and exact 15-workflow profile
    structure without network access or disk writes.
    @param manifest_path {Path} Path to `pi-prompts-contract.json`.
    @param src_dir {Path} Path to `src/` directory containing published assets.
    @return {list[str]} List of diagnostic errors (empty when valid).
    @satisfies DES-025, REQ-133, REQ-134, REQ-135, REQ-136, REQ-137
    """
    errors: list[str] = []
    if manifest_path.is_symlink():
        return [f"Manifest file must not be a symlink: {manifest_path}"]
    if not manifest_path.is_file():
        return [f"Missing contract manifest: {manifest_path}"]

    try:
        raw_text = manifest_path.read_bytes().decode("utf-8")
        data = json.loads(raw_text)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return [f"Invalid JSON manifest {manifest_path}: {exc}"]

    if not isinstance(data, dict):
        return [f"{manifest_path}: root value must be a JSON object"]

    expected_top_keys = {
        "schemaVersion",
        "promptVersion",
        "minPiUseReq",
        "capabilities",
        "files",
        "workflows",
    }
    actual_top_keys = set(data.keys())
    if actual_top_keys != expected_top_keys:
        missing_keys = sorted(expected_top_keys - actual_top_keys)
        extra_keys = sorted(actual_top_keys - expected_top_keys)
        if missing_keys:
            errors.append(f"{manifest_path}: missing top-level keys {missing_keys}")
        if extra_keys:
            errors.append(f"{manifest_path}: unexpected top-level keys {extra_keys}")
        return errors

    schema_version = data["schemaVersion"]
    if type(schema_version) is not int or schema_version != CONTRACT_SCHEMA_VERSION:
        errors.append(
            f"{manifest_path}: schemaVersion must be integer {CONTRACT_SCHEMA_VERSION}, "
            f"got {schema_version!r}"
        )

    prompt_version = data["promptVersion"]
    if not isinstance(prompt_version, str) or not _SEMVER_RE.match(prompt_version):
        errors.append(f"{manifest_path}: invalid promptVersion SemVer {prompt_version!r}")

    min_pi_usereq = data["minPiUseReq"]
    if not isinstance(min_pi_usereq, str) or not _SEMVER_RE.match(min_pi_usereq):
        errors.append(f"{manifest_path}: invalid minPiUseReq SemVer {min_pi_usereq!r}")

    capabilities = data["capabilities"]
    if not isinstance(capabilities, list) or not capabilities:
        errors.append(f"{manifest_path}: capabilities must be a non-empty list")
    else:
        seen_caps: set[str] = set()
        for cap in capabilities:
            if not isinstance(cap, str) or cap not in _ALLOWED_CAPABILITIES:
                errors.append(f"{manifest_path}: unknown capability {cap!r}")
            elif cap in seen_caps:
                errors.append(f"{manifest_path}: duplicate capability {cap!r}")
            else:
                seen_caps.add(cap)
        if "core@1" not in seen_caps:
            errors.append(f"{manifest_path}: capabilities must include 'core@1'")

    files_val = data["files"]
    role_by_prefix = {subdir: role for subdir, role in _PUBLISHED_ASSET_DIRS}
    manifest_file_paths: list[str] = []
    manifest_file_set: set[str] = set()
    src_resolved = src_dir.resolve()

    if not isinstance(files_val, list) or not files_val:
        errors.append(f"{manifest_path}: files must be a non-empty list")
    else:
        for idx, entry in enumerate(files_val):
            if not isinstance(entry, dict) or set(entry.keys()) != {"path", "role", "sha256"}:
                errors.append(f"{manifest_path}: files[{idx}] must have keys path, role, sha256")
                continue
            rel_path = entry["path"]
            role = entry["role"]
            sha256_hex = entry["sha256"]
            if not isinstance(rel_path, str) or not rel_path:
                errors.append(f"{manifest_path}: files[{idx}].path must be a non-empty string")
                continue
            if (
                rel_path.startswith("/")
                or "\\" in rel_path
                or rel_path == "pi-prompts-contract.json"
            ):
                errors.append(f"{manifest_path}: unsafe or disallowed file path {rel_path!r}")
                continue
            parts = tuple(rel_path.split("/"))
            if any(part in ("", ".", "..") for part in parts):
                errors.append(f"{manifest_path}: path traversal or invalid segments in {rel_path!r}")
                continue
            prefix = parts[0]
            if prefix not in role_by_prefix:
                errors.append(f"{manifest_path}: disallowed asset directory in {rel_path!r}")
                continue
            if role != role_by_prefix[prefix]:
                errors.append(
                    f"{manifest_path}: file {rel_path!r} role {role!r} "
                    f"does not match expected {role_by_prefix[prefix]!r}"
                )
            if not isinstance(sha256_hex, str) or not _SHA256_RE.match(sha256_hex):
                errors.append(f"{manifest_path}: invalid sha256 for {rel_path!r}")
            if rel_path in manifest_file_set:
                errors.append(f"{manifest_path}: duplicate file entry {rel_path!r}")
                continue
            manifest_file_set.add(rel_path)
            manifest_file_paths.append(rel_path)

            if _has_symlink_component(src_dir, parts):
                errors.append(f"{manifest_path}: symlink forbidden at {rel_path!r}")
                continue
            target = src_dir.joinpath(*parts)
            if not target.is_file():
                errors.append(f"{manifest_path}: referenced asset missing on disk: {rel_path!r}")
                continue
            try:
                target.resolve().relative_to(src_resolved)
            except ValueError:
                errors.append(f"{manifest_path}: asset escapes source directory: {rel_path!r}")
                continue
            actual_sha = _sha256_file(target)
            if actual_sha != sha256_hex:
                errors.append(
                    f"{manifest_path}: sha256 mismatch for {rel_path!r} "
                    f"(expected {sha256_hex}, actual {actual_sha})"
                )

        if manifest_file_paths != sorted(manifest_file_paths):
            errors.append(f"{manifest_path}: files[] must be sorted lexicographically by path")

    try:
        disk_assets = _collect_published_assets(src_dir)
    except ValueError as exc:
        errors.append(f"{manifest_path}: {exc}")
        disk_assets = []
    disk_file_set = {entry["path"] for entry in disk_assets}
    for extra_on_disk in sorted(disk_file_set - manifest_file_set):
        errors.append(f"{manifest_path}: unexpected unindexed asset on disk: {extra_on_disk!r}")

    if isinstance(prompt_version, str) and _SEMVER_RE.match(prompt_version):
        try:
            actual_prompt_version = _extract_prompt_version(src_dir / "prompts")
            if actual_prompt_version != prompt_version:
                errors.append(
                    f"{manifest_path}: promptVersion {prompt_version!r} does not match "
                    f"prompt front-matter version {actual_prompt_version!r}"
                )
        except ValueError as exc:
            errors.append(f"{manifest_path}: {exc}")

    workflows_val = data["workflows"]
    expected_workflow_keys = {
        "name",
        "kind",
        "file",
        "input",
        "requiredDocs",
        "tools",
        "placeholders",
        "writes",
        "resultFields",
        "allowedNext",
    }
    profiles_by_name = {p.name: p for p in WORKFLOW_PROFILES.values()}
    seen_workflows: set[str] = set()
    workflow_names_order: list[str] = []

    if not isinstance(workflows_val, list) or not workflows_val:
        errors.append(f"{manifest_path}: workflows must be a non-empty list")
    else:
        for idx, wf in enumerate(workflows_val):
            if not isinstance(wf, dict) or set(wf.keys()) != expected_workflow_keys:
                errors.append(f"{manifest_path}: workflows[{idx}] has invalid key set")
                continue
            name = wf["name"]
            if not isinstance(name, str) or not name:
                errors.append(f"{manifest_path}: workflows[{idx}].name must be a non-empty string")
                continue
            if name in seen_workflows:
                errors.append(f"{manifest_path}: duplicate workflow entry {name!r}")
                continue
            seen_workflows.add(name)
            workflow_names_order.append(name)

            kind = wf["kind"]
            if kind not in ("prompt", "legacy"):
                errors.append(f"{manifest_path}: workflow {name!r} has invalid kind {kind!r}")

            wf_file = wf["file"]
            if wf_file != f"prompts/{name}.md" or wf_file not in manifest_file_set:
                errors.append(
                    f"{manifest_path}: workflow {name!r} file {wf_file!r} missing or invalid"
                )

            if wf["input"] not in _ALLOWED_INPUT_MODES:
                errors.append(f"{manifest_path}: workflow {name!r} invalid input {wf['input']!r}")
            if wf["writes"] not in _ALLOWED_WRITES:
                errors.append(
                    f"{manifest_path}: workflow {name!r} invalid writes {wf['writes']!r}"
                )

            tools = wf["tools"]
            if not isinstance(tools, list) or not all(isinstance(t, str) for t in tools):
                errors.append(f"{manifest_path}: workflow {name!r} tools must be a string list")
            else:
                unknown_wf_tools = sorted(set(tools) - ALLOWED_TOOLS)
                if unknown_wf_tools:
                    errors.append(
                        f"{manifest_path}: workflow {name!r} declares unknown tools "
                        f"{unknown_wf_tools}"
                    )
                if len(tools) != len(set(tools)):
                    errors.append(f"{manifest_path}: workflow {name!r} has duplicate tools")

            allowed_next = wf["allowedNext"]
            if not isinstance(allowed_next, list) or not all(
                isinstance(cmd, str) and cmd.startswith("/") and cmd[1:] in _SLASH_COMMANDS
                for cmd in allowed_next
            ):
                errors.append(
                    f"{manifest_path}: workflow {name!r} has invalid allowedNext entries"
                )

            profile = profiles_by_name.get(name)
            if profile is None:
                errors.append(f"{manifest_path}: unknown workflow profile {name!r}")
                continue
            if kind != profile.kind:
                errors.append(
                    f"{manifest_path}: workflow {name!r} kind {kind!r} != expected {profile.kind!r}"
                )
            if wf["input"] != profile.input_mode:
                errors.append(
                    f"{manifest_path}: workflow {name!r} input {wf['input']!r} != {profile.input_mode!r}"
                )
            if wf["requiredDocs"] != list(profile.required_docs):
                errors.append(
                    f"{manifest_path}: workflow {name!r} requiredDocs mismatch"
                )
            if tools != list(profile.tools):
                errors.append(
                    f"{manifest_path}: workflow {name!r} tools mismatch"
                )
            if wf["placeholders"] != profile.placeholders:
                errors.append(
                    f"{manifest_path}: workflow {name!r} placeholders mismatch"
                )
            if wf["writes"] != profile.writes:
                errors.append(
                    f"{manifest_path}: workflow {name!r} writes mismatch"
                )
            if wf["resultFields"] != list(profile.result_fields):
                errors.append(
                    f"{manifest_path}: workflow {name!r} resultFields mismatch"
                )
            if allowed_next != list(profile.allowed_next):
                errors.append(
                    f"{manifest_path}: workflow {name!r} allowedNext mismatch"
                )

        if workflow_names_order != sorted(workflow_names_order):
            errors.append(f"{manifest_path}: workflows[] must be sorted lexicographically by name")

        missing_profiles = sorted(set(profiles_by_name.keys()) - seen_workflows)
        if missing_profiles:
            errors.append(f"{manifest_path}: missing workflow profile(s): {missing_profiles}")

    return errors


def main(argv: list[str] | None = None) -> int:
    """
    @brief CLI entrypoint supporting `--build`, `--check`, `--contract`, and `--check-contract`.
    @param argv {list[str] | None} Optional CLI arguments (defaults to `sys.argv[1:]`).
    @return {int} Exit code 0 on success, 1 on drift or validation error.
    @satisfies DES-023, DES-025, REQ-133
    """
    parser = argparse.ArgumentParser(
        description="Build or verify PI-Prompts self-contained Markdown prompts and contract manifest."
    )
    parser.add_argument(
        "--build",
        action="store_true",
        help="Generate all src/prompts/*.md files from blueprints and partials.",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify src/prompts/*.md files match blueprints and partials with zero drift.",
    )
    parser.add_argument(
        "--contract",
        action="store_true",
        help="Generate root pi-prompts-contract.json manifest deterministically.",
    )
    parser.add_argument(
        "--check-contract",
        action="store_true",
        help="Validate root pi-prompts-contract.json offline against bundled assets and profiles.",
    )
    args = parser.parse_args(argv)

    if args.build and args.check:
        print("ERROR: --build and --check cannot be combined.", file=sys.stderr)
        return 1
    if args.contract and args.check_contract:
        print("ERROR: --contract and --check-contract cannot be combined.", file=sys.stderr)
        return 1

    run_build = args.build or not (args.check or args.contract or args.check_contract)

    try:
        if run_build:
            written = build_all()
            print(f"OK: built {len(written)} prompts into {_PROMPTS_DIR}.")
        if args.check:
            drifts = check_all()
            if drifts:
                for message in drifts:
                    print(f"ERROR: {message}", file=sys.stderr)
                return 1
            print(f"OK: {len(collect_blueprints())} prompts verified with zero drift.")
        if args.contract:
            manifest_path = write_contract_manifest()
            print(f"OK: wrote contract manifest to {manifest_path}.")
        if args.check_contract:
            contract_errors = validate_contract()
            if contract_errors:
                for message in contract_errors:
                    print(f"ERROR: {message}", file=sys.stderr)
                return 1
            print(f"OK: contract manifest {_CONTRACT_PATH} verified with zero errors.")
        return 0
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
