"""@brief Checks verification@1 resumable audit and host-commit@1 delivery contracts.
@details Inspects static Markdown fixtures; no agent runtime execution.
@satisfies REQ-032, REQ-097, REQ-104, REQ-105, REQ-106, REQ-107, REQ-108, REQ-109, REQ-110, REQ-111, REQ-112, REQ-113
"""

import pathlib
import unittest


class ResumableAuditContractTest(unittest.TestCase):
    """@brief Verifies 2-action `req-verification` audit and `host-commit@1` delivery clauses.
    @details Reads repository fixtures; O(n) in total fixture size.
    @satisfies REQ-032, REQ-097, REQ-104, REQ-105, REQ-106, REQ-107, REQ-108, REQ-109, REQ-110, REQ-111, REQ-112, REQ-113
    """

    def test_audit_lifecycle_contract(self):
        """@brief Checks 2-action `req-verification` lifecycle, interruption, and auto-invalidation rules.
        @details Verifies clauses in each auditing prompt; read-only.
        @return {None} No return value.
        @satisfies REQ-097, REQ-104, REQ-105, REQ-106, REQ-107, REQ-108, REQ-113
        """
        root = pathlib.Path(__file__).resolve().parents[1]
        for name in ("change", "check", "cover", "fix", "implement", "new", "refactor"):
            text = (root / "src" / "prompts" / (name + ".md")).read_text(encoding="utf-8")
            with self.subTest(prompt=name):
                for clause in (
                    "`req-verification`",
                    "verification@1",
                    'req-verification({ "action": "status" })',
                    'req-verification({ "action": "record", "items":',
                    "no manual `auditId` or `revision` parameters",
                    "`PENDING`",
                    "never mark `OK` without evidence",
                    "bounded batches",
                    "ERROR: Requirement audit interrupted!",
                    "concrete blocker",
                    "partial ledger counts",
                    "remaining IDs",
                    "auto-invalidates stale verdicts",
                    "from the beginning",
                ):
                    self.assertIn(clause, text)

    def test_commit_attribution_contract(self):
        """@brief Checks `host-commit@1` delivery, provenance, and inherited SRS branches.
        @details Verifies shared delivery clauses; read-only.
        @return {None} No return value.
        @satisfies REQ-032, REQ-109, REQ-110, REQ-111, REQ-112
        """
        root = pathlib.Path(__file__).resolve().parents[1]
        text = (root / "src/instructions/git_commit.md").read_text(encoding="utf-8")
        for clause in (
            "host-commit@1",
            "MUST NEVER run shell `git add`, `git commit`",
            "worktree retention alone does not establish provenance",
            "cannot be attributed",
            "do not delete, overwrite, reset, clean, or stash",
            "`/req-change`",
            'req-verification({ "action": "status" })',
            "pending_count == 0",
            "commit_message",
            "AUTO_GIT_COMMIT=enable",
            "AUTO_GIT_COMMIT=disable",
            "Verify the entire content of every candidate",
            "ERROR: Inherited requirements changes require /req-change!",
            "ERROR: Unrelated or unattributed changes prevent commit!",
            "ERROR: Unexpected staged changes prevent commit!",
        ):
            self.assertIn(clause, text)
        self.assertNotIn("&& echo", text)


if __name__ == "__main__":
    unittest.main()
