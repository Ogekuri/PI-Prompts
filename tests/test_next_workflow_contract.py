"""
@brief Verifies `result@1` next_workflow/next_commands, multi-intent analyze, and cover `ok` contracts.
@details Checks byte-identity of shared consistency/field/step clauses across all
15 prompts, forbidden management commands in `next_commands`, zero-mutation JSON
repair rules, multi-intent dependency-ordered routing in `analyze.md`,
simultaneous `/req-readme` + `/req-flowchart` forwarding in `change`/`new`/`implement`,
`result: "ok"` on confirmed full coverage in `cover.md`, and automatic line
numbers across all 13 prompts containing `analysis_toolkit`.
Complexity: O(N) file reads for N bundled prompts.
@satisfies REQ-060, REQ-064, REQ-067, REQ-068, REQ-069, REQ-076, REQ-077, REQ-078, REQ-087, REQ-092, REQ-093, REQ-132, ANZ-STP-004, ANZ-STP-005, ANZ-STP-007
"""

from __future__ import annotations

import unittest
from pathlib import Path

#: @brief Repository root directory.
_REPO_ROOT = Path(__file__).resolve().parents[1]

#: @brief Directory containing the bundled prompt documents.
_PROMPTS_DIR = _REPO_ROOT / "src" / "prompts"

#: @brief Expected shared CRITICAL consistency bullet.
_CONSISTENCY_BULLET = (
    "- **CRITICAL**: `next_workflow` and `next_commands` MUST agree before "
    "emission: if `next_workflow` describes any required or suggested "
    "follow-up action, the corresponding workflow-defined follow-up MUST be "
    "classified as triggered and its exact slash command MUST be present in "
    "`next_commands`; if `next_commands` is `[]`, `next_workflow` MUST state "
    "that no next action is required; MUST NOT describe an outcome-identified "
    "necessary follow-up action as optional or elective, MUST NOT invent "
    "follow-up actions outside the workflow-defined follow-up commands, and "
    "MUST execute this consistency cross-check immediately before emitting "
    "the final JSON response."
)

#: @brief Expected clarification clause in the shared field bullet.
_FIELD_BULLET_CLAUSE = (
    "A follow-up action identified by this workflow's outcome as the correct "
    "next step is outcome-mandated and MUST NOT be classified as optional."
)

#: @brief Expected clarification clause in the present-results step bullet.
_STEP_BULLET_CLAUSE = (
    "a follow-up action identified by this workflow's outcome as the correct "
    "next step is outcome-mandated and MUST NOT be omitted as optional"
)

#: @brief Expected decision-gate lead sentence in analyze.md Step 2.
_DECISION_GATE_PREFIX = (
    "   - Decision gate: when Step 1 identifies ANY needed follow-up "
    "modification"
)

#: @brief Expected operationally defined trigger sentence in analyze.md.
_TRIGGER_SENTENCE = (
    "If no needed follow-up modification is identified per the decision "
    "gate, use an empty array."
)

#: @brief Shared automatic-line-number statement for extraction guidance.
_LINE_NUMBER_GUIDANCE = (
    "`req-search` and `req-files-search` always emit original source line "
    "numbers."
)

#: @brief Removed option identifier forbidden in bundled extraction guidance.
_REMOVED_LINE_NUMBER_OPTION = "enable-line-numbers"


def _collect_prompt_texts() -> list[tuple[str, str]]:
    """
    @brief Collects bundled prompt documents as read-only fixtures.
    @return {list[tuple[str, str]]} Sorted (file name, document text) pairs.
    @satisfies REQ-074
    """
    prompt_paths = sorted(_PROMPTS_DIR.glob("*.md"))
    return [(path.name, path.read_text(encoding="utf-8")) for path in prompt_paths]


class NextWorkflowContractTest(unittest.TestCase):
    """
    @brief Verifies shared `result@1` next_workflow/next_commands and multi-intent contracts.
    @satisfies REQ-060, REQ-064, REQ-067, REQ-068, REQ-069, REQ-076, REQ-077, REQ-078, REQ-087, REQ-132, ANZ-STP-004, ANZ-STP-005, ANZ-STP-007
    """

    def _lines_containing(self, fragment: str) -> list[str]:
        """@brief Collects every prompt line containing a literal fragment."""
        matched_lines: list[str] = []
        for _, document_text in _collect_prompt_texts():
            for line in document_text.splitlines():
                if fragment in line:
                    matched_lines.append(line)
        return matched_lines

    def test_prompts_contain_consistency_bullet(self) -> None:
        """
        @brief Verifies every bundled prompt contains the consistency bullet.
        @return {None} No return value.
        @satisfies REQ-068, REQ-069, REQ-074
        """
        prompt_texts = _collect_prompt_texts()
        self.assertEqual(len(prompt_texts), 15)
        for prompt_name, document_text in prompt_texts:
            with self.subTest(document=prompt_name):
                self.assertIn(_CONSISTENCY_BULLET, document_text)

    def test_consistency_bullet_is_byte_identical(self) -> None:
        """
        @brief Verifies the consistency bullet has exactly one shared variant.
        @return {None} No return value.
        @satisfies DES-002, REQ-023, REQ-076
        """
        bullet_lines = self._lines_containing("MUST agree before emission")
        self.assertEqual(len(bullet_lines), 15)
        self.assertEqual(len(set(bullet_lines)), 1)
        self.assertEqual(set(bullet_lines), {_CONSISTENCY_BULLET})

    def test_field_bullet_clarification_is_byte_identical(self) -> None:
        """
        @brief Verifies the field bullet clarification is present and unique.
        @return {None} No return value.
        @satisfies REQ-064, REQ-065, DES-002, REQ-023
        """
        clause_lines = self._lines_containing("MUST NOT be classified as optional")
        self.assertEqual(len(clause_lines), 15)
        self.assertEqual(len(set(clause_lines)), 1)
        self.assertIn(_FIELD_BULLET_CLAUSE, clause_lines[0])

    def test_step_bullet_clarification_is_byte_identical(self) -> None:
        """
        @brief Verifies the step bullet clarification is present and unique.
        @return {None} No return value.
        @satisfies REQ-064, REQ-065, DES-002, REQ-023
        """
        clause_lines = self._lines_containing("MUST NOT be omitted as optional")
        self.assertEqual(len(clause_lines), 15)
        self.assertEqual(len(set(clause_lines)), 1)
        self.assertIn(_STEP_BULLET_CLAUSE, clause_lines[0])

    def test_extraction_guidance_uses_automatic_line_numbers_without_option_reference(
        self,
    ) -> None:
        """
        @brief Verifies extraction guidance across all 13 toolkit prompts omits removed option.
        @return {None} No return value.
        @satisfies REQ-087
        """
        extraction_prompt_texts = [
            (name, text)
            for name, text in _collect_prompt_texts()
            if "### 3. Code Extraction: `req-search` / `req-files-search` tools"
            in text
        ]
        self.assertEqual(len(extraction_prompt_texts), 13)
        for prompt_name, document_text in extraction_prompt_texts:
            with self.subTest(document=prompt_name):
                self.assertIn(_LINE_NUMBER_GUIDANCE, document_text)
                self.assertNotIn(_REMOVED_LINE_NUMBER_OPTION, document_text)

    def test_analyze_multi_intent_routing_and_forbidden_commands(self) -> None:
        """
        @brief Verifies `analyze.md` multi-intent classification, ordering, deduplication, and forbidden commands.
        @return {None} No return value.
        @satisfies REQ-064, REQ-092, REQ-093, ANZ-STP-004, ANZ-STP-005, ANZ-STP-007
        """
        prompts = dict(_collect_prompt_texts())
        analyze = prompts["analyze.md"]
        self.assertIn(_DECISION_GATE_PREFIX, analyze)
        self.assertIn(_TRIGGER_SENTENCE, analyze)
        self.assertIn("classify EACH distinct intent independently", analyze)
        self.assertIn("Dependency-order and deduplicate triggered entries", analyze)
        self.assertIn("`tests/`", analyze)
        self.assertNotIn("%%TEST_PATH%%", analyze)
        self.assertIn("NEVER auto-execute follow-up workflows", analyze)
        for cmd in (
            "/req-fix",
            "/req-new",
            "/req-change",
            "/req-cover",
            "/req-implement",
            "/req-refactor",
            "/req-check",
            "/req-references",
            "/req-write",
            "/req-create",
            "/req-recreate",
            "/req-workflow",
            "/req-flowchart",
            "/req-readme",
            "/req-renumber",
        ):
            self.assertIn(cmd, analyze)
        for forbidden in (
            "`/req-wtd`",
            "`/req-continue`",
            "`/req-audit`",
            "`/req-print-result`",
            "self-loop `/req-analyze`",
        ):
            self.assertIn(forbidden, analyze)

    def test_result_v1_cover_ok_and_simultaneous_doc_handoffs(self) -> None:
        """
        @brief Verifies `cover.md` `ok` on full coverage, simultaneous readme+flowchart, and JSON repair rules.
        @return {None} No return value.
        @satisfies REQ-060, REQ-062, REQ-064, REQ-067, REQ-076, REQ-077, REQ-078, REQ-132
        """
        prompts = dict(_collect_prompt_texts())

        # Every prompt enforces result@1, zero extra fields, no mutation on repair, and local vs host repair split.
        for name, text in prompts.items():
            with self.subTest(prompt=name):
                self.assertIn("result@1", text)
                self.assertIn("zero extra fields", text)
                self.assertIn("NEVER re-run repository mutations during JSON repair", text)
                self.assertIn("max 3 local repair attempts, distinct from Pi's single host repair turn", text)
                self.assertIn("1010 Unicode code points", text)

        # cover.md returns result: "ok" when full evidence proves complete coverage.
        cover = prompts["cover.md"]
        self.assertIn('"All requirements are already covered. No changes needed."', cover)
        self.assertIn('`result: "ok"` (no changes needed)', cover)
        self.assertIn("unverified empty diff", cover)

        # Simultaneous /req-readme + /req-flowchart handoffs supported.
        for name in ("change.md", "new.md", "implement.md"):
            with self.subTest(simultaneous_handoff=name):
                self.assertIn("emit BOTH simultaneously when both triggers fire", prompts[name])


if __name__ == "__main__":
    unittest.main()
