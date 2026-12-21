"""
@brief Verifies Node24-or-later runtime and P-C1 release-gate constraints.
@details Checks `.github/workflows/release-markdown.yml` against ACT-001..004:
Node24-or-later runtimes, `ubuntu-latest` runners, exact `origin/master`
ancestry (`git merge-base --is-ancestor`), pre-release prompt/contract/unittest
and tag-version gates, explicit published file list excluding `src/partials/*`,
plus live local git/Python validation tests covering off-branch tags,
similarly-named branches (`origin/master-fix`), mixed versions, drifted prompts,
omitted files, partial exclusion, and a valid release candidate.
Complexity: O(N) line scans plus isolated temp-repo git checks.
@satisfies ACT-001, ACT-002, ACT-003, ACT-004, REQ-125
"""

from __future__ import annotations

import importlib.util
import json
import re
import shutil
import subprocess  # nosec B404
import tempfile
import unittest
from pathlib import Path
from types import ModuleType

#: @brief Repository root directory.
_REPO_ROOT = Path(__file__).resolve().parents[1]

#: @brief Relative path of the release workflow asset under test.
_WORKFLOW_RELATIVE_PATH = Path(".github/workflows/release-markdown.yml")

#: @brief Exact action references whose declared runtime is Node24 or later.
_NODE24_ACTION_ALLOWLIST = frozenset(
    {
        "actions/checkout@v5",
        "mikepenz/release-changelog-builder-action@v6",
        "softprops/action-gh-release@v3",
    }
)

#: @brief Case-insensitive literals forbidden in workflow automation text.
_FORBIDDEN_RUNTIME_LITERALS = (
    "node20",
    "force_javascript_actions_to_node24",
    "actions_allow_use_unsecure_node_version",
)

#: @brief Regex extracting `uses:` action references from workflow lines.
_USES_PATTERN = re.compile(r"^\s*(?:-\s+)?uses:\s*[\"']?(\S+?)[\"']?\s*$")

#: @brief Regex extracting `runs-on:` runner selectors from workflow lines.
_RUNS_ON_PATTERN = re.compile(r"^\s*(?:-\s+)?runs-on:\s*[\"']?(\S+?)[\"']?\s*$")


def _load_workflow_text() -> str:
    """
    @brief Loads the release workflow asset text.
    @return {str} Raw workflow file content.
    @satisfies ACT-001, ACT-002, ACT-003, ACT-004
    """
    return (_REPO_ROOT / _WORKFLOW_RELATIVE_PATH).read_text(encoding="utf-8")


def _load_build_module() -> ModuleType:
    """
    @brief Dynamically loads `scripts/build_prompts.py`.
    @return {ModuleType} Loaded `build_prompts` module.
    @satisfies ACT-003, REQ-125
    """
    script_path = _REPO_ROOT / "scripts" / "build_prompts.py"
    spec = importlib.util.spec_from_file_location("build_prompts", script_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load module spec from {script_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _extract_pattern_matches(workflow_text: str, pattern: re.Pattern[str]) -> list[str]:
    """
    @brief Extracts ordered capture values from workflow lines.
    @param workflow_text {str} Raw workflow file content.
    @param pattern {re.Pattern[str]} Compiled single-capture line pattern.
    @return {list[str]} Captured tokens in document order.
    @satisfies ACT-002, ACT-004
    """
    return [
        match.group(1)
        for match in (pattern.match(line) for line in workflow_text.splitlines())
        if match is not None
    ]


def _run_git(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    """
    @brief Executes a literal git command inside an isolated temp repository.
    @param repo {Path} Temp repository root.
    @param args {str} Git subcommand arguments.
    @return {subprocess.CompletedProcess[str]} Completed process result.
    @satisfies ACT-003
    """
    git_bin = shutil.which("git")
    if git_bin is None:
        raise RuntimeError("git executable not found on PATH")
    return subprocess.run(  # nosec B603
        [git_bin, "-C", str(repo), *args],
        check=False,
        capture_output=True,
        text=True,
    )


class ReleaseWorkflowRuntimeTest(unittest.TestCase):
    """
    @brief Verifies release automation runtime and P-C1 release-gate constraints.
    @satisfies ACT-001, ACT-002, ACT-003, ACT-004, REQ-125
    """

    def test_workflow_asset_exists(self) -> None:
        """
        @brief Verifies the release workflow asset is present at its canonical path.
        @return {None} No return value.
        @satisfies ACT-001
        """
        self.assertTrue((_REPO_ROOT / _WORKFLOW_RELATIVE_PATH).is_file())

    def test_workflow_text_excludes_node20_fallback_literals(self) -> None:
        """
        @brief Verifies workflow text contains no Node20 fallback or forcing literals.
        @return {None} No return value.
        @satisfies ACT-001
        """
        workflow_text = _load_workflow_text().lower()
        occurrences = {
            literal
            for literal in _FORBIDDEN_RUNTIME_LITERALS
            if literal in workflow_text
        }
        self.assertEqual(set(), occurrences)

    def test_action_references_use_node24_capable_versions(self) -> None:
        """
        @brief Verifies every `uses:` reference is in the Node24 allowlist.
        @return {None} No return value.
        @satisfies ACT-002
        """
        workflow_text = _load_workflow_text()
        expected_references = set(_NODE24_ACTION_ALLOWLIST)
        action_references = _extract_pattern_matches(workflow_text, _USES_PATTERN)
        self.assertTrue(action_references)
        for action_reference in action_references:
            with self.subTest(action=action_reference):
                self.assertIn(action_reference, expected_references)

    def test_jobs_run_on_ubuntu_latest_hosted_runners(self) -> None:
        """
        @brief Verifies every job targets the `ubuntu-latest` hosted runner.
        @return {None} No return value.
        @satisfies ACT-004
        """
        workflow_text = _load_workflow_text()
        runner_selectors = _extract_pattern_matches(workflow_text, _RUNS_ON_PATTERN)
        self.assertTrue(runner_selectors)
        for runner_selector in runner_selectors:
            with self.subTest(runner=runner_selector):
                self.assertEqual("ubuntu-latest", runner_selector)

    def test_release_behavior_and_gates_contract(self) -> None:
        """
        @brief Verifies exact ancestry gate, pre-release checks, and explicit asset publishing.
        @details Confirms `git merge-base --is-ancestor`, removal of substring `grep`,
        prompt/contract/test/tag-version gates, and explicit file list excluding
        `src/partials/*` and `src/**/*`.
        @return {None} No return value.
        @satisfies ACT-003, REQ-125
        """
        workflow_text = _load_workflow_text()
        expected_contract_fragments = (
            "'v[0-9]+.[0-9]+.[0-9]+'",
            "check-branch:",
            "build-release:",
            "needs: check-branch",
            "is_master: ${{ steps.check.outputs.is_master }}",
            "if: needs.check-branch.outputs.is_master == 'true'",
            'git merge-base --is-ancestor "${GITHUB_SHA}" origin/master',
            "python3 -B scripts/build_prompts.py --check",
            "python3 -B scripts/build_prompts.py --check-contract",
            "python3 -B -m unittest discover -s tests -t tests -v",
            'mode: "COMMIT"',
            "src/prompts/*",
            "src/instructions/*",
            "src/templates/*",
            "pi-prompts-contract.json",
            "fail_on_unmatched_files: true",
            "generate_release_notes: false",
            "permissions:",
            "contents: write",
            "id-token: write",
            "attestations: write",
        )
        missing_fragments = {
            fragment
            for fragment in expected_contract_fragments
            if fragment not in workflow_text
        }
        self.assertEqual(set(), missing_fragments)
        self.assertNotIn("git branch -r --contains", workflow_text)
        self.assertNotIn("files: src/**/*", workflow_text)
        self.assertNotIn("src/partials/*", workflow_text)

    def test_ancestry_gate_distinguishes_master_from_off_branch_and_master_fix(self) -> None:
        """
        @brief Verifies `git merge-base --is-ancestor` rejects off-branch and `origin/master-fix` tags.
        @return {None} No return value.
        @satisfies ACT-003
        """
        with tempfile.TemporaryDirectory() as tmp_str:
            tmp = Path(tmp_str)
            remote = tmp / "remote.git"
            work = tmp / "work"
            _run_git(tmp, "init", "--bare", str(remote))
            _run_git(tmp, "clone", str(remote), str(work))
            _run_git(work, "config", "user.email", "test@example.com")
            _run_git(work, "config", "user.name", "Test")
            _run_git(work, "checkout", "-b", "master")
            (work / "file.txt").write_text("v1\n", encoding="utf-8")
            _run_git(work, "add", "file.txt")
            _run_git(work, "commit", "-m", "init")
            master_sha = _run_git(work, "rev-parse", "HEAD").stdout.strip()
            _run_git(work, "push", "-u", "origin", "master")

            # Create similarly-named branch origin/master-fix with a diverging commit.
            _run_git(work, "checkout", "-b", "master-fix")
            (work / "file.txt").write_text("v2-fix\n", encoding="utf-8")
            _run_git(work, "add", "file.txt")
            _run_git(work, "commit", "-m", "fix branch")
            master_fix_sha = _run_git(work, "rev-parse", "HEAD").stdout.strip()
            _run_git(work, "push", "-u", "origin", "master-fix")

            # Create another off-branch commit on develop.
            _run_git(work, "checkout", "-b", "develop", master_sha)
            (work / "file.txt").write_text("v2-dev\n", encoding="utf-8")
            _run_git(work, "add", "file.txt")
            _run_git(work, "commit", "-m", "dev branch")
            develop_sha = _run_git(work, "rev-parse", "HEAD").stdout.strip()
            _run_git(work, "push", "-u", "origin", "develop")
            _run_git(work, "fetch", "origin")

            # Valid release candidate on origin/master -> exit 0
            self.assertEqual(
                _run_git(work, "merge-base", "--is-ancestor", master_sha, "origin/master").returncode,
                0,
            )
            # Similarly-named origin/master-fix -> non-zero (whereas substring grep would falsely match!)
            self.assertNotEqual(
                _run_git(work, "merge-base", "--is-ancestor", master_fix_sha, "origin/master").returncode,
                0,
            )
            # Off-branch develop tag -> non-zero
            self.assertNotEqual(
                _run_git(work, "merge-base", "--is-ancestor", develop_sha, "origin/master").returncode,
                0,
            )

    def test_release_candidate_validation_catches_mixed_versions_drift_omission_and_partials(self) -> None:
        """
        @brief Verifies release checks catch mixed versions, prompt drift, omitted files, and exclude partials.
        @return {None} No return value.
        @satisfies ACT-003, REQ-125, REQ-135, REQ-137
        """
        builder = _load_build_module()
        with tempfile.TemporaryDirectory() as tmp_str:
            tmp = Path(tmp_str)
            tmp_src = tmp / "src"
            tmp_bp = tmp / "blueprints"
            shutil.copytree(_REPO_ROOT / "src", tmp_src)
            shutil.copytree(_REPO_ROOT / "scripts" / "prompts_src", tmp_bp)
            manifest_path = builder.write_contract_manifest(tmp / "pi-prompts-contract.json", tmp_src)

            # Valid release candidate passes cleanly and excludes partials
            self.assertEqual(
                builder.check_all(tmp_bp, tmp_src / "partials", tmp_src / "prompts", builder.EXPECTED_PROMPT_NAMES),
                [],
            )
            self.assertEqual(builder.validate_contract(manifest_path, tmp_src), [])
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            self.assertFalse(any(f["path"].startswith("partials/") for f in manifest["files"]))

            # Drifted generated prompt fails check_all and contract check
            fix_prompt = tmp_src / "prompts" / "fix.md"
            original_fix = fix_prompt.read_bytes()
            fix_prompt.write_bytes(original_fix + b"\n")
            self.assertTrue(
                builder.check_all(tmp_bp, tmp_src / "partials", tmp_src / "prompts", builder.EXPECTED_PROMPT_NAMES)
            )
            self.assertTrue(builder.validate_contract(manifest_path, tmp_src))
            fix_prompt.write_bytes(original_fix)

            # Mixed prompt front-matter version fails contract check
            mixed_fix = original_fix.decode("utf-8").replace('version: "0.16.1"', 'version: "0.15.0"', 1)
            fix_prompt.write_bytes(mixed_fix.encode("utf-8"))
            self.assertTrue(builder.validate_contract(manifest_path, tmp_src))
            fix_prompt.write_bytes(original_fix)

            # Omitted published file fails contract check
            omitted = tmp_src / "templates" / "Requirements_Template.md"
            omitted_bytes = omitted.read_bytes()
            omitted.unlink()
            self.assertTrue(builder.validate_contract(manifest_path, tmp_src))
            omitted.write_bytes(omitted_bytes)


if __name__ == "__main__":
    unittest.main()
