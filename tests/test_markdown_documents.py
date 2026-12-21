"""
@brief Verifies standalone Markdown and prompt front-matter contracts.
@details Checks title-first, no-front-matter layout for standalone non-prompt
assets and verifies prompt YAML metadata, folded usage, and following title.
Complexity: O(N) file reads for N standalone documents and prompts.
@satisfies DES-006, DES-008, DES-011, DES-012, DES-013, DES-014, DES-015, DES-016, REQ-027
"""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

#: @brief Repository root directory.
#: @details Resolves the current test file ancestry to the repository root.
_REPO_ROOT = Path(__file__).resolve().parents[1]

#: @brief Glob patterns for non-prompt standalone Markdown documents.
#: @details Covers root docs, canonical docs, and bundled template documents.
_STANDALONE_GLOB_PATTERNS = (
    "README.md",
    "CHANGELOG.md",
    "TODO.md",
    "usereq/docs/*.md",
    "src/templates/*.md",
)

#: @brief Basenames exempt from the level-1 title invariant.
#: @details Exempts README.md while preserving its no-front-matter invariant.
_TITLE_EXCLUDED_BASENAMES = ("README.md",)

#: @brief Canonical SRS document path permitting YAML front matter followed by H1.
_SRS_DOC_REL_PATH = Path("usereq/docs/REQUIREMENTS.md")

#: @brief Marker prefix identifying untouched no-source canonical doc stubs.
_NO_SOURCE_STUB_MARKER = "<system_directive>"

#: @brief Canonical prompt metadata layout with JSON-compatible YAML strings.
#: @details Requires distinct ordered fields, folded multiline usage, and title.
_PROMPT_HEADER = re.compile(
    r'\A---\n'
    r'description: (?P<description>"(?:[^"\\\n]|\\.)*")\n'
    r'argument-hint: (?P<hint>"(?:[^"\\\n]|\\.)*")\n'
    r'version: "(?:[^"\\\n]|\\.)*"\n'
    r'compatibility:\n  pi-usereq: "%%PIUSEREQVERSION%%"\n'
    r'usage: >\n(?P<usage>(?:  [^\n]+\n){2,})'
    r'---\n\n# [^\n]+\n'
)


def _collect_standalone_markdown_paths() -> list[Path]:
    """
    @brief Collects non-prompt standalone Markdown documents under test.
    @details Expands repository-relative glob patterns and returns sorted paths.
    @return {list[pathlib.Path]} Sorted standalone Markdown paths.
    @satisfies DES-006, DES-008
    """
    document_paths: set[Path] = set()
    for pattern in _STANDALONE_GLOB_PATTERNS:
        document_paths.update(_REPO_ROOT.glob(pattern))
    return sorted(document_paths)


class MarkdownDocumentLayoutTest(unittest.TestCase):
    """
    @brief Verifies standalone Markdown layout and prompt metadata.
    @details Checks non-prompt document layout and prompt front-matter schema.
    @satisfies DES-006, DES-008, DES-011, DES-012, DES-013, DES-014, DES-015, DES-016, REQ-027
    """

    def test_documents_start_with_level_one_title(self) -> None:
        """
        @brief Verifies non-exempt non-prompt documents start with a title.
        @details Checks each selected document's first line for the title marker,
        verifying YAML-fronted `REQUIREMENTS.md` carries an H1 title after front
        matter and allowing untouched no-source canonical stubs.
        @return {None} No return value.
        @satisfies DES-006, DES-008
        """
        docs = _collect_standalone_markdown_paths()
        self.assertTrue(any(p.relative_to(_REPO_ROOT) == _SRS_DOC_REL_PATH for p in docs))
        for document_path in docs:
            rel_path = document_path.relative_to(_REPO_ROOT)
            if document_path.name in _TITLE_EXCLUDED_BASENAMES:
                continue
            document_text = document_path.read_text(encoding="utf-8")
            document_lines = document_text.splitlines()
            with self.subTest(document=rel_path):
                self.assertTrue(document_lines)
                if rel_path == _SRS_DOC_REL_PATH and document_text.startswith("---\n"):
                    parts = document_text.split("\n---\n", 1)
                    self.assertEqual(len(parts), 2)
                    body_lines = [ln for ln in parts[1].splitlines() if ln.strip()]
                    self.assertTrue(body_lines and body_lines[0].startswith("# "))
                elif rel_path.parts[:2] == ("usereq", "docs") and document_lines[0].startswith(
                    _NO_SOURCE_STUB_MARKER
                ):
                    self.assertIn("NO_SOURCE_CODE_DETECTED", document_text)
                else:
                    self.assertTrue(document_lines[0].startswith("# "))

    def test_documents_omit_yaml_front_matter(self) -> None:
        """
        @brief Verifies selected non-prompt documents omit YAML front matter.
        @details Checks initial bytes for the front-matter delimiter, permitting
        the canonical SRS document (`usereq/docs/REQUIREMENTS.md`).
        @return {None} No return value.
        @satisfies DES-006
        """
        for document_path in _collect_standalone_markdown_paths():
            rel_path = document_path.relative_to(_REPO_ROOT)
            if rel_path == _SRS_DOC_REL_PATH:
                continue
            document_text = document_path.read_text(encoding="utf-8")
            with self.subTest(document=rel_path):
                self.assertFalse(document_text.startswith("---\n"))

    def test_prompts_have_required_front_matter(self) -> None:
        """
        @brief Verifies each bundled prompt has the required YAML metadata.
        @details Validates delimiters, ordered fields, exact compatibility values,
        multiline folded usage, nonempty strings, usage length, and following title.
        @return {None} No return value.
        @satisfies DES-011, DES-012, DES-013, DES-014, DES-015, DES-016, REQ-027
        """
        prompt_paths = sorted((_REPO_ROOT / "src/prompts").glob("*.md"))
        self.assertTrue(prompt_paths)
        for prompt_path in prompt_paths:
            with self.subTest(document=prompt_path.relative_to(_REPO_ROOT)):
                document_text = prompt_path.read_text(encoding="utf-8")
                match = _PROMPT_HEADER.match(document_text)
                self.assertIsNotNone(match)
                if match is None:
                    continue
                self.assertTrue(json.loads(match.group("description")).strip())
                self.assertTrue(json.loads(match.group("hint")).strip())
                usage = " ".join(line.strip() for line in match.group("usage").splitlines())
                self.assertTrue(usage)
                self.assertLessEqual(len(usage), 1024)


if __name__ == "__main__":
    unittest.main()
