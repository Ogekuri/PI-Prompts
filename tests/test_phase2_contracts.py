"""
@brief Verifies Phase 2 prompt composition, tool, and workflow contracts.
@details Level 0 atomic tests cover `scripts/build_prompts.py` validation and
isolated temp-dir rendering; Level 1 composed tests verify zero partial drift,
version alignment with `README.md`, exact per-prompt tool scoping, SRS
lint/lookup/trace/test integration, compact REFERENCES.md wording, WP-14
workflow fallback, WP-16 conditional handoffs, and token/character budget bounds
across all 15 bundled prompts.
Complexity: O(N) over N bundled prompts and partials.
@satisfies DES-004, DES-022, DES-023, DES-024, REQ-017, REQ-032, REQ-034, REQ-035, REQ-041, REQ-045, REQ-050, REQ-057, REQ-083, REQ-091, REQ-100, REQ-124, REQ-125, REQ-126, REQ-127, REQ-128, REQ-129, REQ-130, REQ-131, REQ-132, REQ-138, REQ-139, REQ-140, RNB-CTX-001, RNB-STP-005, WFL-STP-010
"""

from __future__ import annotations

import importlib.util
import json
import os
import re
import tempfile
import unittest
from pathlib import Path
from types import ModuleType

#: @brief Repository root resolved from this test file ancestry.
_REPO_ROOT = Path(__file__).resolve().parents[1]

#: @brief Path to the deterministic prompt builder script.
_BUILD_SCRIPT_PATH = _REPO_ROOT / "scripts" / "build_prompts.py"

#: @brief Path to `.galias.conf` defining release version-bump rules.
_GALIAS_CONF_PATH = _REPO_ROOT / ".galias.conf"

#: @brief Directory containing prompt composition blueprints.
_BLUEPRINTS_DIR = _REPO_ROOT / "scripts" / "prompts_src"

#: @brief Directory containing canonical reusable partials.
_PARTIALS_DIR = _REPO_ROOT / "src" / "partials"

#: @brief Directory containing generated self-contained bundled prompts.
_PROMPTS_DIR = _REPO_ROOT / "src" / "prompts"

#: @brief Required canonical partial filenames under `src/partials/`.
_EXPECTED_PARTIALS = (
    "analysis_toolkit.md",
    "conflict_table.md",
    "execution_directives.md",
    "iteration_economy.md",
    "json_output_contract.md",
    "static_check_and_test_loop.md",
    "workflow_dag_update.md",
)

#: @brief Exact per-prompt Pre-Execution Tool Availability Check tool sets.
#: @satisfies REQ-127
_EXPECTED_PRE_EXEC_TOOLS: dict[str, tuple[str, ...]] = {
    "write.md": ("req-srs-lookup", "req-srs-lint", "req-result-json-validator"),
    "create.md": (
        "req-search",
        "req-files-search",
        "req-srs-lookup",
        "req-srs-lint",
        "req-result-json-validator",
    ),
    "recreate.md": (
        "req-search",
        "req-files-search",
        "req-srs-lookup",
        "req-srs-lint",
        "req-result-json-validator",
    ),
    "analyze.md": (
        "req-search",
        "req-files-search",
        "req-srs-lookup",
        "req-trace",
        "req-srs-lint",
        "req-result-json-validator",
    ),
    "check.md": (
        "req-search",
        "req-files-search",
        "req-srs-lookup",
        "req-trace",
        "req-srs-lint",
        "req-static-check",
        "req-verification",
        "req-result-json-validator",
    ),
    "change.md": (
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
    "new.md": (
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
    "fix.md": (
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
    "cover.md": (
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
    "implement.md": (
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
    "refactor.md": (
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
    "workflow.md": ("req-search", "req-files-search", "req-result-json-validator"),
    "flowchart.md": ("req-search", "req-files-search", "req-result-json-validator"),
    "readme.md": ("req-search", "req-files-search", "req-result-json-validator"),
    "renumber.md": ("req-srs-lookup", "req-srs-lint", "req-result-json-validator"),
}

#: @brief Regex capturing the Pre-Execution Tool Availability Check line.
_PRE_EXEC_LINE_RE = re.compile(
    r"Before any workflow activity, verify from the session's declared tool list "
    r"\(without invoking mutating tools\) that (?P<tools>.+) are registered and accessible\."
)


def _load_build_module() -> ModuleType:
    """
    @brief Dynamically loads `scripts/build_prompts.py` without mutating `sys.path`.
    @return {ModuleType} Loaded `build_prompts` module.
    @throws RuntimeError If the module spec cannot be created.
    @satisfies DES-023
    """
    spec = importlib.util.spec_from_file_location("build_prompts", _BUILD_SCRIPT_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load module spec from {_BUILD_SCRIPT_PATH}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _read_all_blueprints() -> dict[str, str]:
    """
    @brief Reads all prompt blueprint files into a sorted filename-to-text map.
    @details Loads every `.md` blueprint under `scripts/prompts_src/` as UTF-8.
    @return {dict[str, str]} Blueprint filename mapped to UTF-8 text.
    @satisfies DES-023
    """
    return {
        path.name: path.read_text(encoding="utf-8")
        for path in sorted(_BLUEPRINTS_DIR.glob("*.md"))
    }


def _read_all_prompts() -> dict[str, str]:
    """
    @brief Reads all bundled prompt files into a sorted filename-to-text map.
    @details Loads every `.md` prompt under `src/prompts/` as UTF-8.
    @return {dict[str, str]} Prompt filename mapped to UTF-8 text.
    @satisfies DES-023
    """
    return {
        path.name: path.read_text(encoding="utf-8")
        for path in sorted(_PROMPTS_DIR.glob("*.md"))
    }


class BuildPromptsAtomicTest(unittest.TestCase):
    """
    @brief Level 0 atomic tests for `scripts/build_prompts.py` helpers.
    @details Validates placeholder/tool/tab checks and isolated temp-dir rendering
    for happy, boundary, and error paths without touching repository files.
    @satisfies DES-023, REQ-017, REQ-124, REQ-125
    """

    def setUp(self) -> None:
        """@brief Loads the prompt builder module before each atomic test."""
        self.builder = _load_build_module()

    def test_validate_rendered_prompt_accepts_valid_content(self) -> None:
        """
        @brief Verifies valid prompt text passes static validation.
        @details Checks single `%%ARGS%%`, single unbackticked `%%COMMIT%%`,
        hardcoded literal paths, unbackticked `%%GUIDELINES_FILES%%`, and verified tool names.
        @return {None} No return value.
        @satisfies DES-004, REQ-017, REQ-032, REQ-124, REQ-125, REQ-138
        """
        sample = (
            "# Title\n"
            "Use `req-srs-lookup` on `usereq/docs/REQUIREMENTS.md`, "
            "`src/`, `tests/`, and %%GUIDELINES_FILES%%.\n"
            "1. %%COMMIT%%\n"
            "%%ARGS%%\n"
        )
        self.builder.validate_rendered_prompt("sample.md", sample)

    def test_validate_rendered_prompt_rejects_duplicate_and_backticked_commit(self) -> None:
        """
        @brief Verifies duplicate or inline-backticked `%%COMMIT%%` raises `ValueError`.
        @details Guards against host expansion of the multi-line `git_commit.md`
        block inside prose sentences or more than once per prompt.
        @return {None} No return value.
        @satisfies DES-004, REQ-017, REQ-032, REQ-034
        """
        for bad_text in (
            "1. %%COMMIT%%\n2. %%COMMIT%%\n",
            "If FAIL persists, do NOT execute `%%COMMIT%%`.\n",
            "If FAIL persists, do NOT execute `%%COMMIT%%`.\n2. %%COMMIT%%\n",
        ):
            with self.subTest(bad_text=bad_text), self.assertRaises(ValueError):
                self.builder.validate_rendered_prompt("commit_bad.md", bad_text)

    def test_validate_rendered_prompt_rejects_backticked_path_placeholders(self) -> None:
        """
        @brief Verifies inline-backticked guideline placeholders and removed path placeholders raise `ValueError`.
        @details PI-useReq wraps each guideline entry in backticks during expansion;
        legacy path placeholders (`%%DOC_PATH%%`, `%%SRC_PATHS%%`, `%%TEST_PATH%%`) are rejected unconditionally.
        @return {None} No return value.
        @satisfies DES-004, REQ-017, REQ-138
        """
        for bad_text in (
            "Consult `%%GUIDELINES_FILES%%` for style rules.\n",
            "Read `%%DOC_PATH%%/REQUIREMENTS.md`.\n",
            "Scan %%SRC_PATHS%% for tags.\n",
            "Scan `%%SRC_PATHS%%` for tags.\n",
            "Scan %%TEST_PATH%% for tests.\n",
            "Scan `%%TEST_PATH%%` for tests.\n",
        ):
            with self.subTest(bad_text=bad_text), self.assertRaises(ValueError):
                self.builder.validate_rendered_prompt("paths_bad.md", bad_text)

    def test_validate_rendered_prompt_rejects_unknown_placeholder(self) -> None:
        """
        @brief Verifies unknown `%%...%%` placeholders raise `ValueError`.
        @return {None} No return value.
        @satisfies REQ-017
        """
        with self.assertRaises(ValueError):
            self.builder.validate_rendered_prompt("bad.md", "Token %%UNKNOWN_TOKEN%%")

    def test_validate_rendered_prompt_rejects_tabs_and_duplicate_args(self) -> None:
        """
        @brief Verifies TAB characters and duplicate `%%ARGS%%` raise `ValueError`.
        @return {None} No return value.
        @satisfies REQ-017, REQ-124
        """
        with self.assertRaises(ValueError):
            self.builder.validate_rendered_prompt("tab.md", "line\twith tab\n")
        with self.assertRaises(ValueError):
            self.builder.validate_rendered_prompt("args.md", "%%ARGS%%\n%%ARGS%%\n")

    def test_validate_rendered_prompt_rejects_unverified_tools_and_legacy_flags(self) -> None:
        """
        @brief Verifies unverified tool names, `git-status`, and `req --...` fail.
        @return {None} No return value.
        @satisfies REQ-125
        """
        for bad_text in (
            "Call `req-nonexistent-tool` now.\n",
            "Run git-status first.\n",
            "Run req --static-check now.\n",
        ):
            with self.subTest(bad_text=bad_text), self.assertRaises(ValueError):
                self.builder.validate_rendered_prompt("bad.md", bad_text)

    def test_render_and_check_in_isolated_temp_dir(self) -> None:
        """
        @brief Verifies deterministic build, zero-drift check, and drift detection.
        @return {None} No return value.
        @satisfies DES-023
        """
        with tempfile.TemporaryDirectory() as tmp_str:
            tmp = Path(tmp_str)
            partials = tmp / "partials"
            blueprints = tmp / "blueprints"
            prompts = tmp / "prompts"
            partials.mkdir()
            blueprints.mkdir()
            (partials / "greet.md").write_text("Hello {{WHO}}!\n", encoding="utf-8")
            (blueprints / "demo.md").write_text(
                "# Demo\n{{INCLUDE: greet who=\"Agent\"}}\n",
                encoding="utf-8",
            )

            written = self.builder.build_all(blueprints, partials, prompts)
            self.assertEqual([p.name for p in written], ["demo.md"])
            self.assertEqual(
                (prompts / "demo.md").read_text(encoding="utf-8"),
                "# Demo\nHello Agent!\n",
            )
            self.assertEqual(self.builder.check_all(blueprints, partials, prompts), [])

            (prompts / "demo.md").write_text("# Demo\nDrifted\n", encoding="utf-8")
            drifts = self.builder.check_all(blueprints, partials, prompts)
            self.assertEqual(len(drifts), 1)
            self.assertIn("Drift detected", drifts[0])

    def test_render_blueprint_raises_on_missing_partial_or_unresolved_var(self) -> None:
        """
        @brief Verifies missing partials and unresolved variables fail deterministically.
        @return {None} No return value.
        @satisfies DES-023
        """
        with tempfile.TemporaryDirectory() as tmp_str:
            tmp = Path(tmp_str)
            partials = tmp / "partials"
            partials.mkdir()
            (partials / "needs_var.md").write_text("Value: {{MISSING_VAR}}\n", encoding="utf-8")

            missing_bp = tmp / "missing.md"
            missing_bp.write_text("{{INCLUDE: does_not_exist}}\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                self.builder.render_blueprint(missing_bp, partials)

            unresolved_bp = tmp / "unresolved.md"
            unresolved_bp.write_text("{{INCLUDE: needs_var}}\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                self.builder.render_blueprint(unresolved_bp, partials)

    def test_validate_rendered_prompt_rejects_all_eight_fix_alterations(self) -> None:
        """
        @brief Verifies `validate_rendered_prompt` rejects all 8 P-F1 mutations on valid `fix.md`.
        @details Starts from the real valid rendered `fix.md` and applies each single
        alteration independently, asserting `ValueError` mentioning `fix.md`.
        @return {None} No return value.
        @satisfies DES-004, DES-023, REQ-017, REQ-034, REQ-035, REQ-125, REQ-127
        """
        valid_fix = (_PROMPTS_DIR / "fix.md").read_text(encoding="utf-8")
        self.builder.validate_rendered_prompt("fix.md", valid_fix)

        mutations: dict[str, str] = {
            "omit_args": valid_fix.replace("%%ARGS%%", ""),
            "omit_commit": valid_fix.replace("%%COMMIT%%", "Commit manually."),
            "omit_context_files": valid_fix.replace("%%CONTEXT_FILES%%", ""),
            "lowercase_args": valid_fix.replace("%%ARGS%%", "%%args%%"),
            "malformed_template_path": valid_fix.replace("%%TEMPLATE_PATH%%", "%%TEMPLATE-PATH%%", 1),
            "removed_doc_path": valid_fix.replace("usereq/docs/", "%%DOC_PATH%%/", 1),
            "removed_src_paths": valid_fix.replace("`src/`", "%%SRC_PATHS%%", 1),
            "removed_test_path": valid_fix.replace("`tests/`", "%%TEST_PATH%%", 1),
            "leftover_include": valid_fix.replace("## Purpose\n", "## Purpose\n{{INCLUDE: bad}}\n", 1),
            "slash_command_as_tool": valid_fix.replace("`req-search`", "`req-fix`", 1),
            "bogus_tool_call": valid_fix.replace("req-trace(", "req-bogus(", 1),
            "undeclared_real_tool": valid_fix.replace("## Purpose\n", "## Purpose\nRun `req-srs-lint`.\n", 1),
        }
        for case_name, mutated in mutations.items():
            with self.subTest(case=case_name):
                with self.assertRaises(ValueError) as ctx:
                    self.builder.validate_rendered_prompt("fix.md", mutated)
                self.assertIn("fix.md", str(ctx.exception))

    def test_check_all_detects_crlf_and_missing_inventory_pair(self) -> None:
        """
        @brief Verifies `check_all` catches raw-byte CRLF drift and missing inventory pairs.
        @return {None} No return value.
        @satisfies DES-023
        """
        with tempfile.TemporaryDirectory() as tmp_str:
            tmp = Path(tmp_str)
            partials = tmp / "partials"
            blueprints = tmp / "blueprints"
            prompts = tmp / "prompts"
            partials.mkdir()
            blueprints.mkdir()
            prompts.mkdir()
            (partials / "greet.md").write_text("Hello {{WHO}}!\n", encoding="utf-8")
            (blueprints / "demo.md").write_text(
                "# Demo\n{{INCLUDE: greet who=\"Agent\"}}\n",
                encoding="utf-8",
            )
            self.builder.build_all(blueprints, partials, prompts)

            # CRLF drift must be caught by raw-bytes comparison.
            lf_bytes = (prompts / "demo.md").read_bytes()
            (prompts / "demo.md").write_bytes(lf_bytes.replace(b"\n", b"\r\n"))
            crlf_drifts = self.builder.check_all(blueprints, partials, prompts)
            self.assertEqual(len(crlf_drifts), 1)
            self.assertIn("demo.md", crlf_drifts[0])
            self.assertIn("CRLF", crlf_drifts[0])

            # Restore LF and verify missing inventory pair fails when expected_prompts is enforced.
            (prompts / "demo.md").write_bytes(lf_bytes)
            inv_drifts = self.builder.check_all(
                blueprints,
                partials,
                prompts,
                expected_prompts=frozenset({"demo.md", "missing_pair.md"}),
            )
            self.assertEqual(len(inv_drifts), 1)
            self.assertIn("missing_pair.md", inv_drifts[0])

    def test_workflow_profile_registry_and_exception_paths(self) -> None:
        """
        @brief Independently verifies centralized `WORKFLOW_PROFILES` invariants and failure paths.
        @details Checks all 15 expected workflow profiles against independent test
        expectations (never deriving expected values from `WORKFLOW_PROFILES`), and
        verifies `validate_profile_registry` rejects bad kind/tool/command entries.
        @return {None} No return value.
        @satisfies DES-023, REQ-125, REQ-127
        """
        self.builder.validate_profile_registry()
        self.assertEqual(
            set(self.builder.WORKFLOW_PROFILES.keys()),
            set(_EXPECTED_PRE_EXEC_TOOLS.keys()),
        )
        for filename, expected_tools in _EXPECTED_PRE_EXEC_TOOLS.items():
            profile = self.builder.WORKFLOW_PROFILES[filename]
            with self.subTest(profile=filename):
                self.assertEqual(profile.tools, expected_tools)
                self.assertEqual(profile.kind, "legacy" if filename == "renumber.md" else "prompt")

        # Independent exception path: malformed profile with unknown tool.
        bad_tool_profile = self.builder.WorkflowProfile(
            name="bad",
            kind="prompt",
            input_mode="none",
            required_docs=(),
            tools=("req-unknown-tool",),
            args_count=0,
            commit_count=0,
            writes="none",
            result_fields=("result",),
            allowed_next=(),
            step_count=1,
            lookup_rules="code_only",
            toolkit_srs_trace=None,
            audit_ledger=False,
            response_lang="english",
            result_desc="standard",
            delta_fields="none",
        )
        with self.assertRaises(ValueError):
            self.builder.validate_profile_registry({"bad.md": bad_tool_profile})

        # Independent exception path: declared tools mismatch on canonical prompt.
        valid_fix = (_PROMPTS_DIR / "fix.md").read_text(encoding="utf-8")
        altered_decl = valid_fix.replace("`req-trace`, ", "", 1)
        with self.assertRaises(ValueError) as ctx:
            self.builder.validate_rendered_prompt("fix.md", altered_decl)
        self.assertIn("fix.md", str(ctx.exception))


class Phase2PromptContractsTest(unittest.TestCase):
    """
    @brief Level 1 composed tests verifying Phase 2 repository contracts.
    @details Inspects `.galias.conf`, `src/partials/`, `scripts/prompts_src/`,
    `scripts/build_prompts.py`, and all 15 generated `src/prompts/*.md` files
    as deterministic read-only fixtures.
    @satisfies DES-004, DES-022, DES-023, DES-024, REQ-032, REQ-125, REQ-126, REQ-127, REQ-128, REQ-129, REQ-130, REQ-131, REQ-132, RNB-CTX-001, RNB-STP-005, WFL-STP-010
    """

    def test_partials_exist_and_zero_drift(self) -> None:
        """
        @brief Verifies all 7 required partials exist and generated prompts have zero drift.
        @details Checks every canonical partial file exists and `check_all()` returns empty.
        @return {None} No return value.
        @satisfies DES-022, DES-023
        """
        for filename in _EXPECTED_PARTIALS:
            with self.subTest(partial=filename):
                self.assertTrue((_PARTIALS_DIR / filename).is_file())
        builder = _load_build_module()
        self.assertEqual(builder.check_all(), [])

    def test_galias_conf_tracks_prompt_blueprints(self) -> None:
        """
        @brief Verifies `.galias.conf` bumps `scripts/prompts_src/*.md` on releases.
        @details Prevents version drift between blueprints and generated prompts
        when release automation increments the repository SemVer.
        @return {None} No return value.
        @satisfies DES-023
        """
        config = json.loads(_GALIAS_CONF_PATH.read_text(encoding="utf-8"))
        rules = config.get("ver_rules", [])
        matching_rules = [
            rule
            for rule in rules
            if rule.get("pattern") == "scripts/prompts_src/*.md"
        ]
        self.assertEqual(len(matching_rules), 1)
        self.assertEqual(
            matching_rules[0].get("regex"),
            r'\s*version:\s*"(\d+\.\d+\.\d+)"\n',
        )

    def test_galias_conf_runs_release_build_script(self) -> None:
        """
        @brief Verifies `.galias.conf` configures `scripts/build.sh` to refresh prompts and contract manifest on release.
        @details Prevents `pi-prompts-contract.json` version and SHA-256 drift when galias increments SemVer.
        @return {None} No return value.
        @satisfies DES-023, DES-025, REQ-133, REQ-134
        """
        config = json.loads(_GALIAS_CONF_PATH.read_text(encoding="utf-8"))
        self.assertEqual(config.get("build_script"), "scripts/build.sh")
        release_script = _REPO_ROOT / "scripts" / "build.sh"
        self.assertTrue(release_script.is_file())
        self.assertTrue(os.access(release_script, os.X_OK))
        content = release_script.read_text(encoding="utf-8")
        self.assertIn("--build --contract", content)
        self.assertIn("--check --check-contract", content)

    def test_version_and_formatting_invariants(self) -> None:
        """
        @brief Verifies blueprint/prompt parity, zero tabs, and placeholder/tool compliance without static version checks.
        @details Asserts all 15 blueprints and all 15 generated prompts match by name
        and satisfy `validate_rendered_prompt`.
        @return {None} No return value.
        @satisfies DES-004, DES-023, REQ-017, REQ-032, REQ-124, REQ-125
        """
        builder = _load_build_module()
        blueprints = _read_all_blueprints()
        prompts = _read_all_prompts()
        self.assertEqual(len(blueprints), 15)
        self.assertEqual(len(prompts), 15)
        self.assertEqual(set(blueprints.keys()), set(prompts.keys()))
        for name, text in prompts.items():
            with self.subTest(prompt=name):
                self.assertIn("## Behavior", text)
                builder.validate_rendered_prompt(name, text)

    def test_pre_execution_tool_scoping_is_exact(self) -> None:
        """
        @brief Verifies every prompt's Pre-Execution Check matches its exact tool set.
        @return {None} No return value.
        @satisfies REQ-083, REQ-127
        """
        prompts = _read_all_prompts()
        self.assertEqual(set(prompts.keys()), set(_EXPECTED_PRE_EXEC_TOOLS.keys()))
        for name, expected_tools in _EXPECTED_PRE_EXEC_TOOLS.items():
            with self.subTest(prompt=name):
                match = _PRE_EXEC_LINE_RE.search(prompts[name])
                self.assertIsNotNone(match)
                if match is None:
                    continue
                actual_tools = tuple(re.findall(r"`(req-[a-z-]+)`", match.group("tools")))
                self.assertEqual(actual_tools, expected_tools)

    def test_compact_references_format_across_toolkit_prompts(self) -> None:
        """
        @brief Verifies every toolkit prompt describes compact REFERENCES.md without legacy claims.
        @return {None} No return value.
        @satisfies REQ-126
        """
        prompts = _read_all_prompts()
        toolkit_prompts = [
            (name, text)
            for name, text in prompts.items()
            if "## Source Code Analysis Toolkit" in text
        ]
        self.assertEqual(len(toolkit_prompts), 13)
        for name, text in toolkit_prompts:
            with self.subTest(prompt=name):
                self.assertIn("| Symbol | Kind | Vis | Lines | Brief | Satisfies |", text)
                self.assertIn("## Requirement Traceability Index", text)
                self.assertNotIn("## Symbol Index", text)
                self.assertNotIn("@details", text)

    def test_srs_lint_lookup_trace_and_test_integration(self) -> None:
        """
        @brief Verifies WP-15.3/15.4/15.5 tool gates across target workflow classes.
        @return {None} No return value.
        @satisfies REQ-041, REQ-128, REQ-129, REQ-130, REQ-131, RNB-CTX-001, RNB-STP-005
        """
        prompts = _read_all_prompts()
        for name in ("write.md", "create.md", "recreate.md", "change.md", "new.md"):
            with self.subTest(srs_lint_gate=name):
                self.assertIn("req-srs-lint({})", prompts[name])
                self.assertIn("# SRS Lint Verdict: FAIL", prompts[name])
                self.assertIn("max 2 corrective passes", prompts[name])

        for name in ("change.md", "new.md"):
            with self.subTest(next_ids=name):
                self.assertIn("req-srs-lookup({ include_next_ids: true, limit: 1 })", prompts[name])

        for name in ("analyze.md", "check.md"):
            with self.subTest(readonly_lint_trace=name):
                self.assertIn("req-srs-lint({})", prompts[name])
                self.assertIn("req-trace", prompts[name])

        for name in ("change.md", "new.md", "fix.md", "cover.md", "implement.md", "refactor.md"):
            with self.subTest(req_test_and_trace=name):
                self.assertIn("req-test({ pattern:", prompts[name])
                self.assertIn("req-test({})", prompts[name])
                self.assertIn("req-test({ command:", prompts[name])
                self.assertIn("req-trace", prompts[name])

        renumber = prompts["renumber.md"]
        self.assertIn("PI-useReq >= 0.112", renumber)
        self.assertIn("req-srs-lint({})", renumber)

    def test_wp14_workflow_no_source_placeholder_omits_system_directive(self) -> None:
        """
        @brief Verifies WP-14 plain-Markdown no-source fallback in `workflow.md`.
        @return {None} No return value.
        @satisfies WFL-STP-010
        """
        workflow = _read_all_prompts()["workflow.md"]
        self.assertNotIn("<system_directive>", workflow)
        self.assertNotIn("</system_directive>", workflow)
        self.assertNotIn("configured source directories", workflow)
        self.assertIn("> Status: NO_SOURCE_CODE_DETECTED (EMPTY_WORKFLOW)", workflow)
        self.assertIn(
            "This repository currently contains no analyzable source files under `src/`.",
            workflow,
        )
        self.assertIn("Regenerate `WORKFLOW.md` after source code is added.", workflow)

    def test_hardcoded_single_src_layout_contract(self) -> None:
        """
        @brief Verifies hardcoded single-`src/` layout rules and complete removal of legacy path tokens.
        @return {None} No return value.
        @satisfies DES-024, REQ-017, REQ-138, REQ-139, REQ-140
        """
        prompts = _read_all_prompts()
        removed_tokens = ("%%DOC_PATH%%", "%%SRC_PATHS%%", "%%TEST_PATH%%")
        code_modifying = (
            "change.md",
            "cover.md",
            "fix.md",
            "implement.md",
            "new.md",
            "refactor.md",
        )
        for name, text in prompts.items():
            with self.subTest(prompt=name):
                self.assertIn("Fixed project layout (non-configurable, zero multi-folder source support)", text)
                self.assertIn("canonical docs live in `usereq/docs/`", text)
                self.assertIn("tests live in `tests/`", text)
                self.assertIn("single `src/` directory", text)
                self.assertIn("subfolders of `src/`", text)
                self.assertNotIn("retained solely for", text)
                for token in removed_tokens:
                    self.assertNotIn(token, text)
                self.assertLessEqual(len(text), 40_000)
                if name in code_modifying:
                    self.assertIn("ALL source code MUST reside ONLY inside the single `src/` directory", text)
                    self.assertIn("Error: no source files found in configured directories.", text)
                    self.assertIn("scanning covers only the single `src/` directory", text)
        self.assertIn(
            "strictly under `src/` and `tests/` as needed",
            prompts["implement.md"],
        )
        self.assertIn(
            "do NOT inspect or modify source code or tests in this source-free workflow",
            prompts["write.md"],
        )
        readme = (_REPO_ROOT / "README.md").read_text(encoding="utf-8")
        self.assertNotIn("retained solely for", readme)
        self.assertIn("hardcoded single source directory `src/`", readme)
        self.assertIn("hardcoded directory `usereq/docs/`", readme)
        self.assertIn("hardcoded directory `tests/`", readme)

        scan_paths = (
            list((_REPO_ROOT / "src" / "prompts").glob("*.md"))
            + list((_REPO_ROOT / "src" / "partials").glob("*.md"))
            + list((_REPO_ROOT / "src" / "instructions").glob("*.md"))
            + list((_REPO_ROOT / "src" / "templates").glob("*.md"))
            + list((_REPO_ROOT / "scripts" / "prompts_src").glob("*.md"))
            + [_REPO_ROOT / "README.md", _REPO_ROOT / "usereq" / "docs" / "REQUIREMENTS.md"]
        )
        for path in scan_paths:
            content = path.read_text(encoding="utf-8")
            with self.subTest(artifact=str(path.relative_to(_REPO_ROOT))):
                for token in removed_tokens:
                    self.assertNotIn(token, content)

    def test_wp16_conditional_readme_and_flowchart_handoffs(self) -> None:
        """
        @brief Verifies WP-16 conditional `/req-readme` and `/req-flowchart` handoffs.
        @return {None} No return value.
        @satisfies REQ-132
        """
        prompts = _read_all_prompts()
        for name in ("change.md", "new.md", "implement.md"):
            with self.subTest(prompt=name):
                self.assertIn("`/req-readme`", prompts[name])
                self.assertIn("`/req-flowchart`", prompts[name])
                self.assertIn("usereq/docs/FLOWCHART.md", prompts[name])

    def test_per_prompt_clarity_size_budget(self) -> None:
        """
        @brief Verifies every individual rendered prompt stays within the 40,000-char clarity budget.
        @details Enforces DES-024 per-prompt budget for small-parameter LLMs in 1M context windows.
        @return {None} No return value.
        @satisfies DES-024
        """
        prompts = _read_all_prompts()
        for name, text in prompts.items():
            with self.subTest(prompt=name):
                self.assertLessEqual(len(text), 40_000)

    def test_cross_prompt_byte_identity_invariants(self) -> None:
        """
        @brief Verifies byte-identical shared bullets for REQ-050, REQ-057, REQ-091, REQ-100.
        @return {None} No return value.
        @satisfies REQ-034, REQ-035, REQ-045, REQ-050, REQ-057, REQ-091, REQ-100
        """
        prompts = _read_all_prompts()
        pi_config_lines = {
            line
            for text in prompts.values()
            for line in text.splitlines()
            if "~/.config/pi-usereq" in line
        }
        self.assertEqual(len(pi_config_lines), 1)

        prompt_eng_prompts = [
            name for name, text in prompts.items() if "Agentic_Text_Authoring_Guidance.md" in text
        ]
        self.assertEqual(len(prompt_eng_prompts), 11)
        prompt_eng_lines = {
            line
            for name in prompt_eng_prompts
            for line in prompts[name].splitlines()
            if "Agentic_Text_Authoring_Guidance.md" in line
        }
        self.assertEqual(len(prompt_eng_lines), 1)

        compat_lines = {
            line
            for name in ("change.md", "cover.md", "fix.md", "implement.md", "new.md", "refactor.md")
            for line in prompts[name].splitlines()
            if "backward-compatibility logic or legacy support" in line
        }
        self.assertEqual(len(compat_lines), 1)

        lang_lines = {
            line
            for name in (
                "analyze.md",
                "change.md",
                "check.md",
                "cover.md",
                "fix.md",
                "implement.md",
                "new.md",
                "readme.md",
                "refactor.md",
                "write.md",
            )
            for line in prompts[name].splitlines()
            if "Produce all human-readable final response values in the language" in line
        }
        self.assertEqual(len(lang_lines), 1)

        for name, text in prompts.items():
            with self.subTest(commit_and_context=name):
                if name in ("analyze.md", "check.md"):
                    self.assertNotIn("%%COMMIT%%", text)
                else:
                    self.assertEqual(text.count("%%COMMIT%%"), 1)
                for token in (
                    "%%COMMIT%%",
                    "%%GUIDELINES_FILES%%",
                ):
                    self.assertNotIn(f"`{token}`", text)
                for removed in (
                    "%%DOC_PATH%%",
                    "%%SRC_PATHS%%",
                    "%%TEST_PATH%%",
                ):
                    self.assertNotIn(removed, text)
                self.assertEqual(text.count("%%CONTEXT_FILES%%"), 1)
                self.assertTrue(text.rstrip().endswith("%%CONTEXT_FILES%%"))

    def test_p_f2_full_diff_reverification_commit_and_no_source_guards(self) -> None:
        """
        @brief Verifies P-F2, P-NEW-1, and P-C4 contract fixes across prompts, partials, and git_commit.
        @return {None} No return value.
        @satisfies REQ-020, REQ-028, REQ-029, REQ-032, REQ-097, REQ-107, REQ-109, REQ-112, REQ-130, REQ-132
        """
        prompts = _read_all_prompts()
        git_commit = (_REPO_ROOT / "src" / "instructions" / "git_commit.md").read_text(
            encoding="utf-8"
        )
        self.assertNotIn("&& echo", git_commit)
        self.assertIn("host-commit@1", git_commit)
        self.assertIn("MUST NEVER run shell `git add`, `git commit`", git_commit)
        self.assertIn('req-verification({ "action": "status" })', git_commit)
        self.assertIn("commit_message", git_commit)

        for name in ("change.md", "new.md", "fix.md", "refactor.md", "cover.md", "implement.md"):
            text = prompts[name]
            with self.subTest(code_workflow=name):
                self.assertIn("git status --porcelain", text)
                self.assertIn("stale verdicts after edits are auto-invalidated", text)
                self.assertIn("pending_count > 0", text)
                self.assertIn("NO_SOURCE_CODE_DETECTED", text)
                self.assertIn("`INCOMPLETE` or missing checker", text)
                self.assertIn("do NOT mark tests `N/A` solely because auto-detection failed", text)

        for name in ("change.md", "new.md", "implement.md"):
            text = prompts[name]
            with self.subTest(pre_commit_summary=name):
                summary_pos = text.index("pre-commit change summary")
                commit_pos = text.index("%%COMMIT%%")
                self.assertLess(summary_pos, commit_pos)
                self.assertIn("preserved pre-commit change summary", text)

    def test_p_c4_check_prompt_test_inspection_lint_fail_and_static_incomplete(self) -> None:
        """
        @brief Verifies P-C4a/P-C4b clauses in `check.md`.
        @return {None} No return value.
        @satisfies REQ-028, REQ-098, REQ-099, REQ-115, CHK-STP-002
        """
        check_text = _read_all_prompts()["check.md"]
        self.assertIn("targeted static read-only inspection of `tests/` for `TST-*`", check_text)
        self.assertIn("`req-srs-lint({})` reports `# SRS Lint Verdict: FAIL`", check_text)
        self.assertIn("Block `result: \"ok\"`", check_text)
        self.assertIn("`req-static-check` returns `INCOMPLETE` or missing checker", check_text)
        self.assertIn("never infer `PASS` from empty output", check_text)
        self.assertIn("`req-static-check` returns `NO_SOURCE_CODE_DETECTED`", check_text)
        self.assertIn("route `/req-fix` for defects", check_text)
        self.assertIn("`/req-cover` for missing coverage gaps", check_text)

    def test_p_f3_new_prompt_protects_preexisting_requirements(self) -> None:
        """
        @brief Verifies P-F3 baseline lint guard and delta-only fixes in `new.md`.
        @return {None} No return value.
        @satisfies REQ-008, REQ-118, REQ-128, NEW-STP-004
        """
        new_text = _read_all_prompts()["new.md"]
        self.assertIn("run read-only baseline `req-srs-lint({})`", new_text)
        self.assertIn("pre-existing errors requiring modification of any existing requirement", new_text)
        self.assertIn("restrict corrective passes strictly to newly added IDs and newly added lines", new_text)
        self.assertIn("NEVER alter pre-existing requirements", new_text)
        self.assertIn("already-specified existing requirements", new_text)


if __name__ == "__main__":
    unittest.main()
