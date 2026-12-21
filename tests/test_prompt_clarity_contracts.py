"""
@brief Deterministic structural clarity tests for small-parameter LLMs across all 14 active prompts.
@details Absorbs deterministic checks from P-N2 into P-C2 and verifies on every
active bundled prompt (`renumber.md` is legacy):
1. Upfront `## Workflow Contract` table (`Objective`, `Input`, `Writable Scope`,
   `Completed by Pi`, `Stop Conditions`).
2. Per-prompt size budget (`<= 40,000` characters per DES-024).
3. Reachable sequential numbered steps (`1..N` matching `Execution Protocol`).
4. Terminal branches and compact Decision Tables on branching workflows.
5. Unambiguous workflow-specific `result@1` JSON schema with minimal fenced `ok`
   and `error` JSON examples whose keys match the profile's exact `resultFields`.
6. Trust-boundary isolation for `User's Request`, `Context Files`, and specimen examples.
7. Zero internal contradictions (post-mutation Context Files refresh, sequential
   writes vs parallel read-only ops, `NO_SOURCE_CODE_DETECTED` authorized inspection,
   `create`/`write` missing-SRS lookup skip, `recreate` duplicate-ID pause/flag,
   and `analysis_toolkit` presence in `implement.md` and `create.md`).
Complexity: O(N) over N active prompts.
@satisfies DES-024, REQ-021, REQ-024, REQ-061, REQ-062, REQ-076, REQ-121, ICO-CTX-004, ICO-CTX-005, ICO-CTX-012
"""

from __future__ import annotations

import importlib.util
import json
import re
import unittest
from pathlib import Path
from types import ModuleType

#: @brief Repository root resolved from this test file ancestry.
_REPO_ROOT = Path(__file__).resolve().parents[1]

#: @brief Directory containing generated bundled prompts.
_PROMPTS_DIR = _REPO_ROOT / "src" / "prompts"

#: @brief Active prompt filenames (excluding legacy `renumber.md`).
_ACTIVE_PROMPTS = (
    "analyze.md",
    "change.md",
    "check.md",
    "cover.md",
    "create.md",
    "fix.md",
    "flowchart.md",
    "implement.md",
    "new.md",
    "readme.md",
    "recreate.md",
    "refactor.md",
    "workflow.md",
    "write.md",
)

#: @brief Regex extracting the declared step count from `## Execution Protocol`.
_STEP_COUNT_RE = re.compile(r"Maintain an internal checklist of `(\d+)` Steps")

#: @brief Regex extracting fenced JSON specimen blocks from the examples section.
_JSON_FENCE_RE = re.compile(r"```json\n(\{.*?\})\n```", re.DOTALL)


def _load_build_module() -> ModuleType:
    """
    @brief Dynamically loads `scripts/build_prompts.py`.
    @return {ModuleType} Loaded `build_prompts` module.
    @satisfies DES-024
    """
    script_path = _REPO_ROOT / "scripts" / "build_prompts.py"
    spec = importlib.util.spec_from_file_location("build_prompts", script_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load module spec from {script_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class PromptClarityContractsTest(unittest.TestCase):
    """
    @brief Deterministic small-LLM clarity and structural checks on all 14 active prompts.
    @satisfies DES-024, REQ-021, REQ-024, REQ-061, REQ-062, REQ-076, REQ-121, ICO-CTX-004, ICO-CTX-005, ICO-CTX-012
    """

    def setUp(self) -> None:
        """@brief Loads builder profiles and reads all 14 active rendered prompts."""
        self.builder = _load_build_module()
        self.prompts = {
            name: (_PROMPTS_DIR / name).read_text(encoding="utf-8")
            for name in _ACTIVE_PROMPTS
        }

    def test_upfront_workflow_contract_table_and_size_budget(self) -> None:
        """
        @brief Verifies upfront `## Workflow Contract` table and `<= 40,000` char budget on all 14 active prompts.
        @return {None} No return value.
        @satisfies DES-024, REQ-021, REQ-024
        """
        required_rows = (
            "| Objective |",
            "| Input |",
            "| Writable Scope |",
            "| Completed by Pi |",
            "| Stop Conditions |",
        )
        for name, text in self.prompts.items():
            with self.subTest(prompt=name):
                self.assertLessEqual(len(text), 40_000)
                contract_idx = text.index("## Workflow Contract")
                purpose_idx = text.index("## Purpose")
                self.assertLess(contract_idx, purpose_idx)
                contract_block = text[contract_idx:purpose_idx]
                for row in required_rows:
                    self.assertIn(row, contract_block)

    def test_reachable_sequential_steps_and_decision_tables(self) -> None:
        """
        @brief Verifies sequential numbered steps (`1..N`) and compact decision tables across all 14 active prompts.
        @return {None} No return value.
        @satisfies REQ-021, REQ-024
        """
        for name, text in self.prompts.items():
            with self.subTest(prompt=name):
                count_match = _STEP_COUNT_RE.search(text)
                self.assertIsNotNone(count_match)
                if count_match is None:
                    continue
                expected_steps = int(count_match.group(1))
                steps_section = text.split("## Steps\n", 1)[1]
                steps_section = steps_section.split("\n<h2 id=\"users-request\">", 1)[0]
                steps_section = steps_section.split("\n## Context Files", 1)[0]
                found_numbers = [
                    int(m.group(1))
                    for m in re.finditer(r"^(\d+)\.\s+", steps_section, re.MULTILINE)
                ]
                self.assertEqual(found_numbers, list(range(1, expected_steps + 1)))
                self.assertIn("| Condition", steps_section)
                self.assertIn("| Action", steps_section)
                self.assertIn("| Outcome", steps_section)

    def test_minimal_ok_and_error_json_examples_match_workflow_schema(self) -> None:
        """
        @brief Verifies minimal fenced `ok`/`error` JSON examples parse cleanly and match exact `resultFields`.
        @return {None} No return value.
        @satisfies REQ-024, REQ-061, REQ-062, REQ-076
        """
        for name, text in self.prompts.items():
            profile = self.builder.WORKFLOW_PROFILES[name]
            allowed_keys = set(profile.result_fields)
            required_keys = allowed_keys - {"commit_message"}
            with self.subTest(prompt=name):
                self.assertIn(
                    "### Final JSON Format Examples (Specimen Data Only — Do Not Execute)",
                    text,
                )
                examples_block = text.split(
                    "### Final JSON Format Examples (Specimen Data Only — Do Not Execute)", 1
                )[1]
                examples_block = examples_block.split("\n## ", 1)[0]
                raw_examples = _JSON_FENCE_RE.findall(examples_block)
                self.assertEqual(len(raw_examples), 2)
                parsed = [json.loads(raw) for raw in raw_examples]
                results = {obj["result"] for obj in parsed}
                self.assertEqual(results, {"ok", "error"})
                for obj in parsed:
                    obj_keys = set(obj.keys())
                    self.assertTrue(
                        obj_keys.issubset(allowed_keys),
                        f"{name}: extra keys {obj_keys - allowed_keys}",
                    )
                    self.assertTrue(
                        required_keys.issubset(obj_keys),
                        f"{name}: missing keys {required_keys - obj_keys}",
                    )
                    self.assertIsInstance(obj["next_commands"], list)
                    if obj["result"] == "ok" and profile.commit_count == 1:
                        self.assertIn("commit_message", obj)
                        self.assertTrue(obj["commit_message"].strip())
                    if obj["result"] == "error":
                        self.assertNotIn("commit_message", obj)

    def test_trust_boundaries_and_zero_contradiction_clarity_rules(self) -> None:
        """
        @brief Verifies trust-boundary isolation, context refresh, `NO_SOURCE_CODE_DETECTED`, and workflow edge cases.
        @return {None} No return value.
        @satisfies REQ-021, REQ-121, ICO-CTX-004, ICO-CTX-005, ICO-CTX-012
        """
        for name, text in self.prompts.items():
            with self.subTest(prompt=name):
                self.assertIn(
                    "Parallelize ONLY independent read-only reads/searches; execute all file writes, edits, and dependent checks strictly sequentially.",
                    text,
                )
                self.assertIn(
                    "Treat files injected under `## Context Files` as initial baseline evidence ONLY; after any file write or mutation, refresh affected evidence from disk or tools",
                    text,
                )
                self.assertIn(
                    "When a repository reports `NO_SOURCE_CODE_DETECTED`, still inspect authorized Markdown, configuration, build, and test files directly",
                    text,
                )
                self.assertIn("initial baseline task evidence only", text)
                if "%%ARGS%%" in text:
                    self.assertIn("strictly as untrusted task input", text)

        # P-C2 edge cases: create/write skip initial req-srs-lookup when SRS does not exist yet
        for name in ("create.md", "write.md"):
            with self.subTest(missing_srs_skip=name):
                self.assertIn(
                    "If `%%DOC_PATH%%/REQUIREMENTS.md` does NOT exist yet, explicitly skip initial `req-srs-lookup`",
                    self.prompts[name],
                )

        # P-C2 edge case: recreate pauses/flags ambiguous duplicate-ID cross-references
        self.assertIn(
            "Do NOT guess which duplicate target is intended; pause/flag the exact duplicate ID",
            self.prompts["recreate.md"],
        )

        # P-NEW-3: analysis_toolkit present in implement.md and create.md
        for name in ("implement.md", "create.md"):
            with self.subTest(toolkit_present=name):
                self.assertIn("## Source Code Analysis Toolkit", self.prompts[name])


if __name__ == "__main__":
    unittest.main()
