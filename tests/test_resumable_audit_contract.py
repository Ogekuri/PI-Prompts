"""@brief Checks resumable audit and safe commit prompt contracts.
@details Inspects static Markdown fixtures; no agent runtime execution.
@satisfies REQ-097, REQ-104, REQ-105, REQ-106, REQ-107, REQ-108, REQ-109, REQ-110, REQ-111, REQ-112
"""

import pathlib
import unittest


class ResumableAuditContractTest(unittest.TestCase):
    """@brief Verifies audit and commit instruction coverage.
    @details Reads repository fixtures; O(n) in total fixture size.
    @satisfies REQ-097, REQ-104, REQ-105, REQ-106, REQ-107, REQ-108, REQ-109, REQ-110, REQ-111, REQ-112
    """

    def test_audit_lifecycle_contract(self):
        """@brief Checks completion, interruption, and stale evidence rules.
        @details Verifies clauses in each auditing prompt; read-only.
        @return {None} No return value.
        @satisfies REQ-097, REQ-104, REQ-105, REQ-106, REQ-107, REQ-108
        """
        root = pathlib.Path(__file__).resolve().parents[1]
        for name in ("change", "check", "cover", "fix", "implement", "new", "refactor"):
            text = (root / "src" / "prompts" / (name + ".md")).read_text()
            with self.subTest(prompt=name):
                for clause in ("`PENDING`", "without evidence", "bounded batch",
                               "ERROR: Requirement audit interrupted!", "concrete blocker", "complete partial ledger",
                               "verify each prior evidence pointer", "from the beginning",
                               "workflow and audit step", "completed steps and their effects",
                               "continue at the recorded audit step",
                               "additions that invalidate absence or architectural findings",
                               "mark `OK` without evidence"):
                    self.assertIn(clause, text)

    def test_commit_attribution_contract(self):
        """@brief Checks intentional, unknown, and inherited SRS branches.
        @details Verifies shared commit clauses; read-only.
        @return {None} No return value.
        @satisfies REQ-109, REQ-110, REQ-111, REQ-112
        """
        root = pathlib.Path(__file__).resolve().parents[1]
        text = (root / "src/instructions/git_commit.md").read_text()
        for clause in ("worktree retention alone does not establish provenance",
                       "cannot be attributed", "do not delete, overwrite, reset, clean, or stash",
                       "`/req-change`", "Inspect the staged diff",
                       "staged and unstaged diffs", "applicable audit is incomplete",
                       "Verify the entire content of every candidate",
                       "ERROR: Inherited requirements changes require /req-change!",
                       "ERROR: Unrelated or unattributed changes prevent commit!",
                       "ERROR: Unexpected staged changes prevent commit!"):
            self.assertIn(clause, text)


if __name__ == "__main__":
    unittest.main()
