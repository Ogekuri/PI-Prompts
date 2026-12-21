"""
@brief Offline unit tests for the v1 `pi-prompts-contract.json` generator and verifier.
@details Verifies deterministic repeatability across two generations, valid
repository manifest compliance, and negative/failure paths: wrong SHA-256,
missing profile, duplicate workflow/file, `..` path traversal, symlink asset,
unexpected extra file on disk, unknown tool, invalid schemaVersion/SemVer, and
exclusion of `partials/`, `scripts/`, and the manifest itself from `files[]`.
Complexity: O(N) over N bundled assets and 15 workflow entries.
@satisfies DES-025, REQ-133, REQ-134, REQ-135, REQ-136, REQ-137
"""

from __future__ import annotations

import copy
import importlib.util
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from types import ModuleType

#: @brief Repository root resolved from this test file ancestry.
_REPO_ROOT = Path(__file__).resolve().parents[1]

#: @brief Path to `scripts/build_prompts.py`.
_BUILD_SCRIPT_PATH = _REPO_ROOT / "scripts" / "build_prompts.py"

#: @brief Path to repository `src/` directory.
_SRC_DIR = _REPO_ROOT / "src"

#: @brief Path to repository root `pi-prompts-contract.json`.
_CONTRACT_PATH = _REPO_ROOT / "pi-prompts-contract.json"


def _load_build_module() -> ModuleType:
    """
    @brief Dynamically loads `scripts/build_prompts.py` without mutating `sys.path`.
    @return {ModuleType} Loaded `build_prompts` module.
    @throws RuntimeError If the module spec cannot be created.
    @satisfies DES-025, REQ-133
    """
    spec = importlib.util.spec_from_file_location("build_prompts", _BUILD_SCRIPT_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load module spec from {_BUILD_SCRIPT_PATH}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _copy_published_src(dest_src: Path) -> None:
    """
    @brief Copies only published `src/` asset folders into an isolated temp directory.
    @param dest_src {Path} Destination `src/` directory path.
    @return {None} No return value.
    @satisfies REQ-135
    """
    for folder in ("prompts", "instructions", "templates"):
        shutil.copytree(_SRC_DIR / folder, dest_src / folder)


class ContractManifestTest(unittest.TestCase):
    """
    @brief Verifies `pi-prompts-contract.json` generation and offline verification.
    @satisfies DES-025, REQ-133, REQ-134, REQ-135, REQ-136, REQ-137
    """

    def setUp(self) -> None:
        """@brief Loads `scripts/build_prompts.py` before each test."""
        self.builder = _load_build_module()

    def test_repo_contract_manifest_is_valid_and_deterministic(self) -> None:
        """
        @brief Verifies committed `pi-prompts-contract.json` passes offline validation and is repeatable.
        @return {None} No return value.
        @satisfies DES-025, REQ-133, REQ-134, REQ-135, REQ-136
        """
        self.assertEqual(self.builder.validate_contract(_CONTRACT_PATH, _SRC_DIR), [])
        committed_bytes = _CONTRACT_PATH.read_bytes()

        with tempfile.TemporaryDirectory() as tmp_str:
            tmp = Path(tmp_str)
            first = self.builder.write_contract_manifest(tmp / "c1.json", _SRC_DIR)
            second = self.builder.write_contract_manifest(tmp / "c2.json", _SRC_DIR)
            self.assertEqual(first.read_bytes(), second.read_bytes())
            self.assertEqual(first.read_bytes(), committed_bytes)

        manifest = json.loads(committed_bytes.decode("utf-8"))
        self.assertEqual(manifest["schemaVersion"], 1)
        self.assertEqual(manifest["minPiUseReq"], "0.113.0")
        self.assertEqual(
            manifest["capabilities"],
            ["core@1", "result@1", "verification@1", "host-commit@1"],
        )
        self.assertEqual(len(manifest["workflows"]), 15)
        kinds = {wf["name"]: wf["kind"] for wf in manifest["workflows"]}
        self.assertEqual(kinds["renumber"], "legacy")
        self.assertEqual(sum(1 for kind in kinds.values() if kind == "prompt"), 14)
        self.assertNotIn("native", set(kinds.values()))
        for entry in manifest["files"]:
            self.assertFalse(entry["path"].startswith("partials/"))
            self.assertFalse(entry["path"].startswith("scripts/"))
            self.assertNotEqual(entry["path"], "pi-prompts-contract.json")

    def test_validate_contract_rejects_corrupted_manifest_variants(self) -> None:
        """
        @brief Verifies offline validator rejects wrong sha256, missing profile, duplicates, traversal, unknown tool, and bad schema/version.
        @return {None} No return value.
        @satisfies REQ-137
        """
        with tempfile.TemporaryDirectory() as tmp_str:
            tmp = Path(tmp_str)
            tmp_src = tmp / "src"
            _copy_published_src(tmp_src)
            base_manifest = self.builder.build_contract_manifest(tmp_src)

            cases: list[tuple[str, dict[str, object]]] = []

            # 1. Wrong sha256
            bad_sha = copy.deepcopy(base_manifest)
            bad_sha["files"][0]["sha256"] = "0" * 64
            cases.append(("wrong_sha256", bad_sha))

            # 2. Missing workflow profile
            missing_wf = copy.deepcopy(base_manifest)
            missing_wf["workflows"] = [
                wf for wf in missing_wf["workflows"] if wf["name"] != "fix"
            ]
            cases.append(("missing_profile", missing_wf))

            # 3. Duplicate workflow entry
            dup_wf = copy.deepcopy(base_manifest)
            dup_wf["workflows"].append(copy.deepcopy(dup_wf["workflows"][0]))
            cases.append(("duplicate_workflow", dup_wf))

            # 4. Duplicate file entry
            dup_file = copy.deepcopy(base_manifest)
            dup_file["files"].append(copy.deepcopy(dup_file["files"][0]))
            cases.append(("duplicate_file", dup_file))

            # 5. Path traversal (..)
            traversal = copy.deepcopy(base_manifest)
            traversal["files"][0]["path"] = "prompts/../README.md"
            cases.append(("path_traversal", traversal))

            # 6. Unknown tool in workflow
            bad_tool = copy.deepcopy(base_manifest)
            bad_tool["workflows"][0]["tools"].append("req-bogus-tool")
            cases.append(("unknown_tool", bad_tool))

            # 7. Invalid schemaVersion (int 2 and bool True)
            bad_schema_int = copy.deepcopy(base_manifest)
            bad_schema_int["schemaVersion"] = 2
            cases.append(("invalid_schema_version_int", bad_schema_int))

            bad_schema_bool = copy.deepcopy(base_manifest)
            bad_schema_bool["schemaVersion"] = True
            cases.append(("invalid_schema_version_bool", bad_schema_bool))

            # 8. Invalid version formats (leading v / prerelease)
            bad_prompt_ver = copy.deepcopy(base_manifest)
            bad_prompt_ver["promptVersion"] = "v0.16.1"
            cases.append(("invalid_prompt_version", bad_prompt_ver))

            bad_min_ver = copy.deepcopy(base_manifest)
            bad_min_ver["minPiUseReq"] = "0.112.1-beta.1"
            cases.append(("invalid_min_version", bad_min_ver))

            for case_name, payload in cases:
                manifest_file = tmp / f"{case_name}.json"
                manifest_file.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
                with self.subTest(case=case_name):
                    errors = self.builder.validate_contract(manifest_file, tmp_src)
                    self.assertTrue(errors, f"Expected validation failure for {case_name}")

    def test_validate_contract_rejects_unexpected_extra_file_and_symlink(self) -> None:
        """
        @brief Verifies offline validator rejects unindexed extra files and symlinks on disk.
        @return {None} No return value.
        @satisfies REQ-135, REQ-137
        """
        with tempfile.TemporaryDirectory() as tmp_str:
            tmp = Path(tmp_str)
            tmp_src = tmp / "src"
            _copy_published_src(tmp_src)
            manifest_path = self.builder.write_contract_manifest(tmp / "contract.json", tmp_src)
            self.assertEqual(self.builder.validate_contract(manifest_path, tmp_src), [])

            # Unexpected extra file on disk
            extra_file = tmp_src / "templates" / "Unexpected.md"
            extra_file.write_text("# Unexpected\n", encoding="utf-8")
            extra_errors = self.builder.validate_contract(manifest_path, tmp_src)
            self.assertTrue(any("Unexpected.md" in err for err in extra_errors))
            extra_file.unlink()

            # Symlink inside published asset directory
            outside_target = tmp / "outside.md"
            outside_target.write_text("# Outside\n", encoding="utf-8")
            symlink_path = tmp_src / "templates" / "link.md"
            os.symlink(outside_target, symlink_path)
            symlink_errors = self.builder.validate_contract(manifest_path, tmp_src)
            self.assertTrue(any("Symlink" in err or "symlink" in err for err in symlink_errors))

    def test_validate_contract_skips_static_prompt_version_alignment(self) -> None:
        """
        @brief Verifies offline validator allows differing valid SemVer promptVersion without static version checks.
        @return {None} No return value.
        @satisfies REQ-125, REQ-137
        """
        with tempfile.TemporaryDirectory() as tmp_str:
            tmp = Path(tmp_str)
            tmp_src = tmp / "src"
            _copy_published_src(tmp_src)
            manifest = self.builder.build_contract_manifest(tmp_src)
            manifest["promptVersion"] = "9.9.9"
            manifest_path = tmp / "different_version.json"
            manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
            self.assertEqual(self.builder.validate_contract(manifest_path, tmp_src), [])


if __name__ == "__main__":
    unittest.main()
