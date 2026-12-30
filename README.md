> [!CAUTION]
> ### 🚨 STRICTLY EXPERIMENTAL — PROOF OF CONCEPT (PRE-ALPHA)
>
> ![Status: Proof of Concept](https://img.shields.io/badge/Status-Proof_of_Concept-red?style=flat-square) ![Stage: Pre-Alpha](https://img.shields.io/badge/Stage-Pre--Alpha-critical?style=flat-square) ![Maintenance: Personal Use Only](https://img.shields.io/badge/Scope-Personal_Use_Only-important?style=flat-square) ![Issues: Closed](https://img.shields.io/badge/Issues_%26_PRs-Not_Accepted-inactive?style=flat-square)
>
> **PLEASE READ CAREFULLY BEFORE USING THIS SOFTWARE:**
>
> * **Very Early Stage:** This project is currently a raw **Proof of Concept (PoC)** in a **pre-alpha** state. It is nowhere near production-ready and may contain severe bugs, breaking changes, or incomplete logic.
> * **Personal Use Only:** This repository is developed, maintained, and shared strictly for **personal use**.
> * **No Support or Feature Requests:** Please **do not** open issues, bug reports, or feature requests. They will not be addressed or accepted at this stage of development.
> * **No Warranty:** This software is provided **"AS IS"**, without warranty of any kind, express or implied. You may use it strictly for **testing and evaluation purposes** at your own sole risk.

# PI-Prompts / pi-prompts (0.17.0)

<p align="center">
  <img src="https://img.shields.io/badge/license-GPL--3.0-491?style=flat-square" alt="License: GPL-3.0">
  <img src="https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-6A7EC2?style=flat-square&logo=terminal&logoColor=white" alt="Platforms">
  <img src="https://img.shields.io/badge/docs-live-b31b1b" alt="Docs">
</p>

<p align="center">
<strong>The <u>prompts</u> for <strong>useReq/req</strong> project.</strong><br>
This repository maintains the generated prompt set in `src/prompts/` (composed from `scripts/prompts_src/` and `src/partials/` via `scripts/build_prompts.py`), the documentation templates in `src/templates/`, the reusable instruction snippets in `src/instructions/`, and the v1 cross-repository contract manifest `pi-prompts-contract.json` used by the useReq SRS-driven workflow (`Requirements -> Design -> Implementation -> Verification`).
</p>

<p align="center">
  <a href="#feature-highlights">Feature Highlights</a> |
  <a href="#quick-start">Quick Start</a> |
  <a href="#requirements">Requirements</a> |
  <a href="#users-guide">User's Guide</a> |
  <a href="#acknowledgments">Acknowledgments</a>
</p>

<p align="center">
🚧 <strong>STAGE:</strong> PRE-ALPHA 📝 - Proof-of-Concept (PoC) - Work in Progress 🏗️ 🚧<br>
⚠️ <strong>IMPORTANT NOTICE</strong>: Created with <a href="https://www.npmjs.com/package/pi-usereq"><strong>PI-useReq/pi-usereq</strong></a> 🤖✨ ⚠️
</p>

# Feature Highlights

A prompt-and-template repository with a deterministic standard-library Python composer and offline contract verifier: no runtime application is bundled, and every published asset is a Markdown artifact or the `pi-prompts-contract.json` manifest consumed by SRS-driven agent workflows.

- Prompt catalog with 15 task-specialized prompt cards in `src/prompts/` (14 active `prompt` workflows plus `renumber.md` retained as `legacy` fallback) composed deterministically from `scripts/prompts_src/*.md` and `src/partials/*.md` via `scripts/build_prompts.py`.
- Bundled prompts under `src/prompts/` begin with YAML front matter (`description`, `argument-hint`, `version`, `compatibility.pi-usereq: "%%PIUSEREQVERSION%%"`, multiline folded `usage`) followed by a level-1 title; standalone templates under `src/templates/` start directly with a level-1 title and omit YAML front matter.
- Structured for small-parameter LLMs in 1M context windows (`<= 40,000` characters per prompt) with upfront Workflow Contract tables, compact decision tables, minimal fenced `ok`/`error` `result@1` JSON examples, 2-action session-scoped `req-verification` (`status`/`record`), and `host-commit@1` delivery.
- Shared shell-safety contract across prompts: linear commands only, explicit option termination (`--`) for `rg`/`git grep` patterns starting with `-`/`--`, and no substitution-based shell composition.
- Four reusable templates in `src/templates/`: `Agentic_Text_Authoring_Guidance.md`, `Document_Source_Code_in_Doxygen_Style.md`, `HDT_Test_Authoring_Guide.md`, and `Requirements_Template.md`.
- Two reusable instruction snippets in `src/instructions/`: `git_commit.md` (injected via `%%COMMIT%%` under `host-commit@1` for provenance verification and `commit_message` delivery) and `git_read-only.md` (injected via `%%COMMIT%%` into mutating workflows when `AUTO_GIT_COMMIT=disable` to forbid git mutations while keeping working-tree edits intact).
- Root `pi-prompts-contract.json` (schema v1, capabilities `core@1`, `result@1`, `verification@1`, `host-commit@1`) records SHA-256 hashes of all published assets and the 15 workflow profiles for offline verification.
- Guideline files for `%%GUIDELINES_FILES%%` are resolved from the host project at installation time; none are bundled in this repository.
- Tag-driven release workflow validates `origin/master` ancestry (`git merge-base --is-ancestor`), prompt drift, contract manifest, unit tests, and tag-version alignment before publishing `src/prompts/*`, `src/instructions/*`, `src/templates/*`, and `pi-prompts-contract.json` (excluding `src/partials/*`) on GitHub-hosted `ubuntu-latest` runners with a Node24-or-later runtime.

# Quick Start

Bring-up follows the flow Install -> Configure -> Execute.

1. **Install:** clone this repository (or download a GitHub Release bundle containing `src/prompts/*`, `src/instructions/*`, `src/templates/*`, and `pi-prompts-contract.json`) and keep it versioned alongside your useReq project.
2. **Configure:** copy the prompts from `src/prompts/`, the templates from `src/templates/`, the snippets from `src/instructions/`, and `pi-prompts-contract.json` into your target installation paths (or verify offline via `scripts/build_prompts.py --check-contract`).
3. **Execute:** select the prompt that matches the task type (see the [User's Guide](#users-guide) prompt catalog) and provide only the request details required by that workflow.

# Requirements

- A Git client to clone and version this repository alongside the host project.
- A prompt-host runtime that renders the bundled Markdown prompts and orchestrates repository validation, worktree isolation, tool gates (`req-verification`), and host commits (`host-commit@1`), such as PI-useReq (`minPiUseReq: 0.113.0` for `result@1`, `verification@1`, and `host-commit@1`).
- GitHub-hosted `ubuntu-latest` runners with a Node24-or-later JavaScript runtime, required only to execute the release automation when publishing a release.
- Python 3.10 or later (standard library only) to run `scripts/build_prompts.py` and the repository unit tests.
- No third-party runtime libraries are required.

# User's Guide

## Install

1. Clone this repository, or download the published release assets (`src/prompts/*`, `src/instructions/*`, `src/templates/*`, and `pi-prompts-contract.json`) attached to a GitHub Release for a tagged version (`v<major>.<minor>.<patch>`).
2. Copy the required prompt files from `src/prompts/` into your target prompt installation path.
3. Copy the required templates from `src/templates/` into your target docs/template installation path.
4. Copy the instruction snippets from `src/instructions/` for host-side `%%COMMIT%%` injection (`git_commit.md` when `AUTO_GIT_COMMIT=enable`; `git_read-only.md` when `AUTO_GIT_COMMIT=disable`).
5. Copy `pi-prompts-contract.json` when your host performs offline SHA-256 and capability verification; keep installation-time placeholders preserved exactly (see [Advanced Configuration](#advanced-configuration)). Guideline files for `%%GUIDELINES_FILES%%` come from your host project, not from this repository.

## Execute

- Select prompts by their documented purpose and scope; prompts are intentionally specialized and non-interchangeable.
- Provide the change request text plus the canonical documentation set of the host project (`usereq/docs/` with `REQUIREMENTS.md`, `WORKFLOW.md`, `REFERENCES.md`).
- Read-only prompts (`analyze`, `check`) never modify tracked files; mutating workflows verify `req-verification` / scope gates and emit `commit_message` in the validated `result@1` JSON for host-managed commit (`host-commit@1`).

## Advanced Configuration

- Installation-time placeholders MUST remain byte-identical so host-side substitution stays valid:
  - `%%ARGS%%`
  - `%%COMMIT%%`
  - `%%CONTEXT_FILES%%`
  - `%%DOC_PATH%%`
  - `%%GUIDELINES_FILES%%`
  - `%%PIUSEREQVERSION%%`
  - `%%PROMPT%%`
  - `%%SRC_PATHS%%`
  - `%%TEMPLATE_PATH%%`
  - `%%TEST_PATH%%`
- `%%DOC_PATH%%` resolves to the hardcoded canonical docs directory `usereq/docs/`; `REFERENCES.md` is generated by the `req-references` tool, not by a bundled prompt.
- `%%SRC_PATHS%%` resolves to the hardcoded single source directory `src/` (zero configurability and zero multi-folder source support; all source code resides exclusively inside `src/`, organized in subfolders of `src/`). The plural identifier `%%SRC_PATHS%%` is retained solely for `PI-useReq` contract compatibility.
- `%%TEST_PATH%%` resolves to the hardcoded test directory `tests/`.
- Auditing workflows (`check`, `change`, `new`, `fix`, `cover`, `implement`, `refactor`) declare the session-scoped 2-action `req-verification` tool (`status` and `record`) to track requirement verdicts and host tool gates.
- Adding or removing prompt/template files requires an explicit change request with a corresponding `usereq/docs/REQUIREMENTS.md` update and regeneration via `python3 -B scripts/build_prompts.py --build --contract`.

## Prompt Catalog

| Prompt | Purpose | Select when |
| --- | --- | --- |
| `analyze` | Produce a read-only analysis report and multi-intent routing. | You need read-only investigation, structured evidence, and dependency-ordered follow-up commands. |
| `change` | Update requirements and implement corresponding changes. | Existing requirement behavior must change (non-additive edits in `REQUIREMENTS.md`). |
| `check` | Run the Full-SRS requirements check. | You need requirement-by-requirement compliance audit (`req-verification`, `req-srs-lint`, `req-static-check`) without edits or test execution. |
| `cover` | Cover uncovered existing requirements. | Requirements are already defined and only minimal implementation deltas are needed for uncovered IDs. |
| `create` | Draft SRS from existing source code. | Implementation exists and you must bootstrap/update `REQUIREMENTS.md` from code evidence. |
| `fix` | Fix a defect without changing requirements. | Behavior is incorrect relative to existing requirements and must be restored. |
| `flowchart` | Generate `FLOWCHART.md` from source code. | You need primary execution-flow documentation regeneration only. |
| `implement` | Implement source code from requirements. | `REQUIREMENTS.md` is authoritative and you must build missing implementation/test coverage. |
| `new` | Add a new requirement and corresponding implementation. | Requested behavior is additive and can be implemented by appending new requirement IDs. |
| `readme` | Align root `README.md` with implementation evidence. | Only user-facing README coverage must be updated from external interface evidence. |
| `recreate` | Reorganize and update SRS from source evidence. | You must rewrite SRS structure while preserving existing IDs and optionally appending new IDs. |
| `refactor` | Optimize internals without requirement changes. | Internal maintainability/performance improvements are required without user-visible behavior changes. |
| `renumber` | Renumber SRS requirement IDs deterministically (`legacy`). | Retained for legacy hosts; `PI-useReq >= 0.112` executes `/req-renumber` natively without an agent. |
| `workflow` | Generate `WORKFLOW.md` from source code. | You need runtime execution model documentation regeneration only. |
| `write` | Draft SRS from user request text. | No authoritative implementation exists; requirements must be drafted directly from user intent. |

## Uninstall

1. Remove the prompt, template, instruction, and contract manifest files copied into the host project installation paths during Install.
2. Delete the cloned repository directory.
3. No registry entries, caches, or other persistent artifacts are created by this repository.

# Documentation

## Repository Layout

```text
├── .github/workflows/release-markdown.yml   # tag-triggered release automation (Node24-or-later runners)
├── pi-prompts-contract.json                 # deterministic v1 cross-repository contract manifest & SHA-256 index
├── scripts/
│   ├── build_prompts.py                     # deterministic prompt composer, drift checker, and contract generator/verifier
│   └── prompts_src/                         # 15 prompt composition blueprints referencing src/partials/*.md
├── src/
│   ├── prompts/                             # 15 generated self-contained prompt cards (with YAML front matter)
│   ├── partials/                            # 7 canonical reusable prompt partials (source-only, excluded from releases)
│   ├── templates/                           # 4 standalone authoring guides (Agentic Text, Doxygen, HDT Tests, SRS)
│   └── instructions/                        # host-commit@1 delivery (git_commit.md) and git read-only (git_read-only.md) snippets
├── tests/                                   # standard-library Python unit and contract test suites
└── usereq/docs/                             # canonical SRS set: REQUIREMENTS, WORKFLOW, REFERENCES
```

## Bundled Templates

| Template | Purpose | How it works |
| --- | --- | --- |
| `src/templates/Agentic_Text_Authoring_Guidance.md` | Agentic instruction authoring standard. | Governs creation, review, and update of LLM-consumed prompts, skills, and instruction documents. |
| `src/templates/Document_Source_Code_in_Doxygen_Style.md` | Source-code documentation standard. | Enforces tiered LLM-native Doxygen output (Tier 1 full docs, Tier 2 `@brief`), Section 4 tag taxonomy, and Markdown prompt exemptions. |
| `src/templates/HDT_Test_Authoring_Guide.md` | Unit-test authoring standard. | Defines Generator/Refactorer modes, deterministic HDT constraints, and isolated temp-dir testing rules. |
| `src/templates/Requirements_Template.md` | SRS authoring template. | Defines RFC 2119-only requirement writing rules, stable requirement IDs, depth-3 subsections, and `/req-renumber` governance. |

## Bundled Instruction Snippets

| Instruction | Purpose |
| --- | --- |
| `src/instructions/git_commit.md` | Canonical `host-commit@1` delivery block injected through `%%COMMIT%%` into mutating prompts when `AUTO_GIT_COMMIT=enable` (verifies `req-verification` readiness and provenance, emits `commit_message` in the final JSON, and forbids shell `git add`/`git commit`). |
| `src/instructions/git_read-only.md` | Git read-only restriction block injected through `%%COMMIT%%` into mutating workflows when `AUTO_GIT_COMMIT=disable`, forbidding git state-mutating commands while preserving authorized working-tree edits. |

## Release Process

1. Push a tag matching `v<major>.<minor>.<patch>` whose commit is an ancestor of `origin/master`.
2. The `check-branch` job verifies exact ancestry via `git merge-base --is-ancestor "${GITHUB_SHA}" origin/master`.
3. The `build-release` job runs `scripts/build_prompts.py --check`, `scripts/build_prompts.py --check-contract`, `python3 -B -m unittest discover -s tests -t tests -v`, verifies tag version alignment against `pi-prompts-contract.json` and all prompt front matter, builds the changelog, and uploads only `src/prompts/*`, `src/instructions/*`, `src/templates/*`, and `pi-prompts-contract.json` (never `src/partials/*`).
4. All workflow jobs run on GitHub-hosted `ubuntu-latest` runners with a Node24-or-later JavaScript runtime; no Node20 fallback or transitional forcing variables are used.

## Building & Running the Tests

```bash
python3 -B scripts/build_prompts.py --build --contract
python3 -B scripts/build_prompts.py --check --check-contract
python3 -B -m unittest discover -s tests -t tests -v
```

## Changelog

Release history is maintained in `CHANGELOG.md`, generated per release by the release automation.

# License

This project is licensed under the [GNU General Public License v3.0](LICENSE). The software is provided "AS IS", for personal use only — see the caution notice at the top of this document.

# Acknowledgments

- [PI-useReq](https://github.com/Ogekuri/PI-useReq): companion project where the prompts of this repository are used to populate the prompts in its `src/resources` folder.
- Prompt management is implemented in this separate project to keep prompt-content maintenance focused on this project's own requirements, independent of their subsequent use in PI-useReq.
- The release automation builds on [actions/checkout](https://github.com/actions/checkout), [mikepenz/release-changelog-builder-action](https://github.com/mikepenz/release-changelog-builder-action), and [softprops/action-gh-release](https://github.com/softprops/action-gh-release).
