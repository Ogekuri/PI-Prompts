# Changelog

## [0.18.1](https://github.com/Ogekuri/PI-Prompts/compare/v0.18.0..v0.18.1) - 2026-12-30
### 🐛  Bug Fixes
- add scripts/build.sh to galias build_script to refresh contract [useReq] *(release)*

## [0.18.0](https://github.com/Ogekuri/PI-Prompts/compare/v0.17.0..v0.18.0) - 2026-12-30
### 🚜  Changes
- BREAKING CHANGE: remove %%DOC_PATH%%, %%SRC_PATHS%%, and %%TEST_PATH%% [useReq] *(placeholders)*
- align catalog to hardcoded single src/ layout [useReq] *(prompts)*

## [0.17.0](https://github.com/Ogekuri/PI-Prompts/compare/v0.16.0..v0.17.0) - 2026-12-22
### ⛰️  Features
- add v1 pi-prompts-contract.json generator, verifier, and SRS requirements [useReq] *(contract)*
  Append additive SRS requirements DES-025 and REQ-133..REQ-137 defining the frozen v1 cross-repository contract manifest. Extend scripts/build_prompts.py with --contract, --check-contract, and importable validate_contract verifier; generate root pi-prompts-contract.json (capabilities: core@1, minPiUseReq: 0.112.1) and add offline unit tests in tests/test_contract_manifest.py.

### 🐛  Bug Fixes
- harden build validation, audit diffs, commit checks, and new SRS guard [useReq] *(prompts)*
  Enforce canonical 15-prompt inventory, raw-byte CRLF checks, placeholder cardinality, and declared-vs-used tool verification in scripts/build_prompts.py. Fix dead usereq/docs glob in test_markdown_documents.py. Inspect complete working-tree deltas, re-verify invalidated OK IDs after fix passes, preserve pre-commit summary before commit, fix git_commit.md staged diff ordering without shell chaining, add NO_SOURCE_CODE_DETECTED guards, and protect pre-existing SRS IDs in new.md.
- sync blueprint versions and remove inline backticked placeholders [useReq] *(prompts)*
  Add scripts/prompts_src/*.md version rule to .galias.conf and bump all 15 prompt blueprints to 0.16.0 to eliminate build_prompts drift.; Replace inline backticked %%COMMIT%% prose references with 'the commit step' and drop redundant enclosing backticks around %%GUIDELINES_FILES%%, %%SRC_PATHS%%, and %%TEST_PATH%%, regenerating src/prompts/*.md.; Strengthen validate_rendered_prompt in scripts/build_prompts.py to reject duplicate %%COMMIT%% and backticked block/path placeholders.; Derive expected prompt version dynamically from README.md and add regression unit tests in tests/test_phase2_contracts.py.

### 🚜  Changes
- add Verilog/SV Doxygen and test guide support [useReq] *(VERILOG)*
- remove static version checks and regenerate contract in CI [useReq] *(release)*
- upgrade CI release gates, small-LLM clarity, result@1, verification@1, and host-commit@1 [useReq] *(prompts)*
  Update SRS requirements (DES-024, ACT-003, REQ-021..132, ANZ-STP-004..007, CHK-STP-002, ICO-CTX-004..012) and implement P-C1..P-C4 + P-NEW-3. Harden release-markdown.yml with merge-base ancestry, pre-release checks, and explicit asset list excluding partials. Add upfront Workflow Contract tables, decision tables, per-prompt 40k char budget, analysis_toolkit in implement/create, multi-intent analyze routing, cover ok on verified coverage, result@1 examples, 2-action req-verification, host-commit@1 delivery, and clarity contract tests.

### ✨  Refactor
- centralize declarative workflow profiles with byte-identical output [useReq] *(builder)*
  Introduce immutable WorkflowProfile registry (WORKFLOW_PROFILES) in scripts/build_prompts.py unifying prompt metadata, placeholder cardinality, declared tool order, write scopes, result fields, and allowed follow-ups. Validate registry invariants and enforce profile rules while keeping all 15 rendered src/prompts/*.md byte-for-byte identical.

### 📚  Documentation
- align README with front matter, partials layout, contract manifest, and tools [useReq] *(readme)*
  Correct factual discrepancies in README.md: document prompt YAML front matter vs template layout, add %%PIUSEREQVERSION%% placeholder, add Agentic_Text_Authoring_Guidance.md template, replace references-generation with req-references, document req-verification and host-commit@1/git_read-only.md behavior, document scripts/build_prompts.py, scripts/prompts_src/, src/partials/, pi-prompts-contract.json, and updated release asset list.

## [0.16.0](https://github.com/Ogekuri/PI-Prompts/compare/v0.14.0..v0.16.0) - 2026-12-14
### 🐛  Bug Fixes
- Fix version number.

### 🚜  Changes
- apply Phase 2 v0.15.0 SRS tools, partials, and prompt updates [useReq] *(prompts)*
  Update REQUIREMENTS.md (DES-022..024, REQ-125..132, WP-13/14/15/16) for v0.15.0.; Add 7 shared partials in src/partials/, 15 blueprints in scripts/prompts_src/, and deterministic builder/verifier scripts/build_prompts.py.; Integrate req-srs-lookup, req-trace, req-srs-lint, req-test, compact REFERENCES.md format, and exact per-prompt Pre-Execution Tool Checks across all 15 prompts.; Retain renumber.md at v0.15.0 with req-srs-lint and PI-useReq >= 0.112 non-agentic usage note.; Replace workflow.md no-source <system_directive> payload with plain structured Markdown (WP-14) and add conditional /req-readme and /req-flowchart handoffs in change/new/implement (WP-16).; Reduce total bundled prompt footprint from 87,634 to 57,234 tokens (-34.7%) and add HDT unit test suite tests/test_phase2_contracts.py (31/31 tests pass).

## [0.14.0](https://github.com/Ogekuri/PI-Prompts/compare/v0.13.0..v0.14.0) - 2026-12-13
### ⛰️  Features
- Add .usereq.conf file.

### 🐛  Bug Fixes
- Fix promtps version number.
- Update .galias.conf file.

### 🚜  Changes
- apply Phase 1 prompt, template, instruction, and SRS improvements [useReq] *(prompts)*
  SRS: update usereq/docs/REQUIREMENTS.md (v0.10.0) adding DES-017..021, REQ-114..124, RNB-STP-009 and updating affected workflow/template/instruction requirements.
  Instructions: replace nonexistent git-status tool with bash git status --porcelain in git_commit.md and clarify AUTO_GIT_COMMIT=disable git-write restriction in git_read-only.md.
  Templates: adopt tiered Doxygen policy and valid multi-language tags, align Requirements_Template.md RFC 2119 examples and subsystem grouping, and integrate HDT_Test_Authoring_Guide.md with direct-edit JSON workflows.
  Prompts: resolve readme/check/analyze/renumber/workflow defects, introduce impact-scoped audits and define-once DAG call-traces, align unit-test rules, scope tool checks, bound retries, add pre-commit fail gates, deduplicate guidelines and Present results, add trust boundaries, and clean cross-prompt inconsistencies.
  Verification: cli-usereq static-check clean; python3 -m unittest discover -s tests -t tests passed 16/16; 439/439 SRS requirement IDs verified OK.
- drop pinned prompt version from DES-013 [useReq] *(requirements)*
  Remove the specific version pin from DES-013: prompt version values are release-managed data updated automatically during release phases.
  Relax tests/test_markdown_documents.py _PROMPT_HEADER to validate the version field as any quoted string instead of the pinned 0.12.24 value.
  Verification: req-static-check clean; python3 -m unittest discover -s tests -t tests passed 16 tests; requirement audit 428/428 IDs OK.
- rename compatibility key to pi-usereq [useReq] *(prompts)*
  Update DES-013 to require compatibility.pi-usereq instead of compatibility.cli-usereq in usereq/docs/REQUIREMENTS.md.
  Rename the front-matter compatibility key to pi-usereq in all 15 bundled prompts, preserving the %%PIUSEREQVERSION%% token exactly.
  Align tests/test_markdown_documents.py prompt-header regex with the updated DES-013 contract.
  Verification: req-static-check clean; python3 -m unittest discover -s tests -t tests passed 16 tests; requirement audit 428/428 IDs OK.

## [0.13.0](https://github.com/Ogekuri/PI-Prompts/compare/v0.12.0..v0.13.0) - 2026-12-11
### ⛰️  Features
- Add YAML tang on prompts.
- add mandatory no-config-modification rule to all prompts [useReq] *(prompts)*
  Requirements: add REQ-100, REQ-101, REQ-102 mandating a byte-identical CRITICAL bullet in every bundled prompt forbidding any modification of pi-cli or pi-usereq extension configuration, in particular to make req-static-check tests pass.
  Implementation: insert the canonical bullet as the first CRITICAL bullet of the '## Absolute Rules, Non-Negotiable' section in all 15 bundled prompts under src/prompts/.
  Verification: byte-identity and placement verified 15/15; unit tests 13/13 pass; static check reports only 3 pre-existing baseline ruff I001 findings in untouched test files.
- Add mandatory requirements check.
- Require self-contained agent requests. *(handoff)*
- prevent fixed-width commit line breaks [useReq] *(git-commit)*

### 🐛  Bug Fixes
- sort stdlib imports; land config-path prompt clarification [useReq] *(tests)*
  Reorder stdlib imports in 3 test files to fix ruff I001 findings.; Add REQ-103: config bullet must name ~/.pi and ~/.config/pi-usereq paths.; Update the byte-identical CRITICAL bullet in all 15 bundled prompts.; No test semantics changed; 13/13 unit tests pass; req-static-check clean.
- Delete .pi-usereq.json file.
- Update .pi-usereq.json file.
- Update .gitignore file.
- remove obsolete line-number option guidance [useReq] *(prompts)*
  Fix: retain automatic line-number guidance without removed-option references.
  Tests: add a regression check for all extraction prompts.
- enforce next_workflow/next_commands consistency [useReq] *(prompts)*
  Add byte-identical CRITICAL bullet enforcing next_workflow/next_commands agreement in all 15 bundled prompts (DES-002, REQ-023, REQ-074, REQ-076).; Add analyze.md Step 2 decision gate: every identified follow-up maps to exactly one branch; obsolete-test boundary maps to /req-fix; operational trigger definition (REQ-068, REQ-069, ANZ-STP-005, ANZ-STP-007).; Clarify outcome-identified follow-ups are outcome-mandated, never optional, in shared next_commands contract bullets.; Add reproducer test tests/test_next_workflow_contract.py; no SRS changes.
- Update .pi-usereq.json conf.
- Fix WORKFLOW.md file.
- emit final status line on every prompt termination path [useReq] *(prompts)*
  Add the canonical fixed-report close with STATUS: ERROR to every early error termination branch in fix, change, cover, implement, new, refactor, and check prompts.; Emit STATUS: OK for no-op success terminations in check and cover.; Apply the same contract to git_commit.md dirty-repository, no-change, and unclean-post-commit paths.; Add a reproducer unit test enforcing exact status lines on all termination paths.; Update WORKFLOW.md and REFERENCES.md.
- Remove .pi-usereq.json file.

### 🚜  Changes
- treat external static-check findings as out-of-scope [useReq] *(prompts)*
  Add REQ-098/REQ-099 to the SRS: ignore static-analysis warnings and failures originating from external packages and dependencies (security and implementation findings) and rate static-check OK when all project code-base issues are resolved even if the tool terminates in error. Scope the req-static-check re-run loop to the project code base and add the byte-identical canonical interpretation bullet to change, check, cover, fix, implement, new, and refactor prompts.
- require context-first analysis and ordered search tools [useReq] *(prompts)*
  Define separate lookup priorities for canonical documents and source files.
  Align all 15 workflows with ICO-CTX-008 and ICO-CTX-012 through ICO-CTX-014.
- integrate user request with SRS requirements [useReq] *(implement)*
- tighten no-compat default bypass rule [useReq] *(prompts)*
  Enforce no backward-compatibility as a default in change-implementing prompts, bypassable only via explicit specific User's Request indications. Revise REQ-089, add REQ-090 (bypass gate) and REQ-091 (byte-identical canonical Behavior bullet in change/cover/fix/implement/new/refactor). Verification: req-static-check clean; 13 tests and 75 subtests passed.
- default to no legacy compatibility [useReq] *(prompts)*
  Update requirements and implementation prompts to require explicit user requests for legacy support.
- align source extraction instructions [useReq] *(prompts)*
  Requirements: REQ-087, REQ-088
  Prompts: align line-number and exact-source extraction guidance.
- mandate pre-execution req tool availability check [useReq] *(prompts)*
  REQUIREMENTS.md v0.9.2: add REQ-083, REQ-084, REQ-085 requiring every
  bundled prompt to verify req-search, req-files-search, req-static-check,
  req-references, and req-result-json-validator availability before any
  activity and to terminate with result=error otherwise.
  All 15 bundled prompts: add byte-identical "Mandatory Pre-Execution Tool
  Availability Check" directive as first CRITICAL bullet of the Execution
  Directives section, with exact diagnostic ERROR: Required tools are not
  registered or accessible!
- BREAKING CHANGE: use req-prefixed tools in prompts and requirements [useReq] *(prompts)*
  Align prompt tool references and SRS requirements with canonical names.
- BREAKING CHANGE: scope result JSON validation in prompts and requirements [useReq] *(prompts)*
  Require result-json-validator before every final response.
  Restrict validation guidance to the final structured result JSON.
- mandate json-validator validation of final JSON output [useReq] *(prompts)*
  REQUIREMENTS: extend REQ-076 to json-validator validation rules; add
  REQ-077 mandating tool execution on the final JSON object before
  emission and REQ-078 forbidding presumed correctness and emission
  while the structure is invalid.
  Prompts: add byte-identical json-validator validation sentences to
  the Absolute-Rules JSON contract bullet and the present-results
  Serialize bullet of all 15 bundled prompts.
- mandate empty-workflow output when no source is detected [useReq] *(workflow)*
  Add WFL-STP-008..010: the workflow prompt detects the no-source
  outcome on prescribed source paths and overwrites WORKFLOW.md with
  the byte-exact empty-workflow system_directive content that marks
  the req-workflow skill and command as unnecessary and deprecated.
  Update the SRS to v0.9.1 and reflect the no-source fallback in the
  runtime model document.
- BREAKING CHANGE: define mandatory workflow JSON contracts [useReq] *(prompts)*
  Update requirements and align prompt-specific output fields and workflow model.
- BREAKING CHANGE: define JSON response contract in SRS and prompts [useReq] *(prompts)*
  Specify structured outcomes, diagnostics, and mandatory follow-up commands.
- BREAKING CHANGE: emit parseable status keywords [useReq] *(prompts)*
  REQ-061 and REQ-073: update terminal status and early error exits. Align the commit instruction and workflow model.
- BREAKING CHANGE: add parseable result fences [useReq] *(prompts)*
  REQ-070: specify summary and next-workflow fences across prompts. Update requirements and resource documentation.
- unify mandatory-only Next Workflow fence guidance [useReq] *(prompts)*
  REQUIREMENTS.md: add REQ-063..REQ-069 for byte-identical next-step bullet; all 15 prompts: emit next-step only when mandatory, single ~~~text fence, no prose; analyze.md: align present-results bullet, keep 4 allowed follow-up commands; WORKFLOW.md: document the two byte-identical present-results bullets
- emit terminal status line via dedicated present-results bullet [useReq] *(prompts)*
  REQUIREMENTS.md: add REQ-060, REQ-061, REQ-062 mandating a dedicated terminal-status bullet in every present-results step.; src/prompts/*.md: move the STATUS: OK / STATUS: ERROR emission out of the PRINT bullet into its own byte-identical bullet placed after the Next Workflow content.; WORKFLOW.md: record the new byte-identical present-results status bullet invariant for PROC:main.
- bind response language to User's Request in eight prompts [useReq] *(prompts)*
  Add REQ-057..REQ-059 defining placement, scope, and artifact-English boundary of the response-language rule.; Insert the byte-identical CRITICAL bullet into the Absolute Rules, Non-Negotiable section of analyze, change, cover, fix, new, readme, refactor, and write.; Keep report schema headings, exact strings, status line, commands, and identifiers byte-identical.; Update WORKFLOW.md runtime-model notes for the response-language bullet.
- enforce User's Request response language in nine prompts [useReq] *(prompts)*
  Add REQ-051..REQ-056 defining the response-language contract, its placement in the present-results step, byte-identical reuse, literal exemptions, artifact-scope boundary, and the no-User-Request exemption.; Insert the byte-identical two-bullet contract into analyze, change, check, cover, fix, new, readme, refactor, and write prompts.; Keep report schema headings, error/warning strings, status line, commands, identifiers, requirement IDs, paths, and placeholders byte-identical.; Update WORKFLOW.md runtime-model notes for the response-language contract.
- add agentic workflow dispatch [useReq] *(prompts)*
  Traceability: ANZ-STP-004, ANZ-STP-005, ANZ-STP-007, FIX-STP-012
- set final Summary limit to 1010 UTF-8 characters [useReq] *(prompts)*
  Update REQ-043 in usereq/docs/REQUIREMENTS.md from 1024 to 1010 UTF-8 characters.; Update present-results Summary limit from 1024 to 1010 UTF-8 characters across all 15 bundled prompts in src/prompts/.

### 📚  Documentation
- Update REFERENCES.md document. [useReq] *(references)*

### ◀️  Revert
- Roll back branch to de3b4bd5 (de3b4bd5d0fe0ec8b3d35f887cc9d9bb3a3610cc).
- Roll back branch to a2c8ec72 (a2c8ec72a94ce7505c2f2ff3f5172ebcd1aa2bc7).

## [0.12.0](https://github.com/Ogekuri/PI-Prompts/compare/v0.11.0..v0.12.0) - 2026-11-09
### 🐛  Bug Fixes
- Minimal prompts edit.

### 🚜  Changes
- instruct agents to use Agentic_Text_Authoring_Guidance [useReq] *(prompts)*
  Add canonical bullet to all 15 bundled prompts: use %%TEMPLATE_PATH%%/Agentic_Text_Authoring_Guidance.md when creating, reviewing, or updating LLM-consumed instructions; Insert bullet in ## Professional Personas right after the Prompt Engineer persona, byte-identical across prompts; Add REQ-048..REQ-050 to REQUIREMENTS.md encoding instruction content, mandatory designation, placement, and byte-identity
- mandate TEMPLATE_PATH prefix and HDT guide usage instruction [useReq] *(prompts)*
  Add REQ-045/REQ-046/REQ-047: prompt references to the four template files MUST use the %%TEMPLATE_PATH%%/ prefix; every test-authorizing prompt MUST instruct the agent to use %%TEMPLATE_PATH%%/HDT_Test_Authoring_Guide.md, naming its mandatory HDT unit-test authoring purpose (Generator and Refactorer modes).; Update the unit-test instruction bullet in change/check/cover/fix/implement/new/refactor prompts with byte-identical canonical phrasing (check.md keeps its conditional specialization).; Verification: static-check clean; python3 -m pytest tests -q: 7 passed, 49 subtests, 0 failed; WORKFLOW.md unchanged (static Markdown src, no runtime-model impact); REFERENCES.md regeneration N/A (no processable source files).

## [0.11.0](https://github.com/Ogekuri/PI-Prompts/compare/v0.10.0..v0.11.0) - 2026-11-09
### ⛰️  Features
- import Agentic_Text_Authoring_Guidance, add ATG reqs [useReq] *(templates)*
  Import Agentic_Text_Authoring_Guidance.md verbatim under src/templates as the mandatory agentic text-authoring guideline for LLM-consumed instruction artifacts.
  REQUIREMENTS.md: declare the ATG prefix, add the template artifact row and structure-tree entry, and append section 3.21 with requirements ATG-001 through ATG-052 derived from the guidance file as Source of Truth.
  REFERENCES.md: register the fourth template with line count and purpose.
  Verification: static-check clean; unit tests 7 passed, 0 failed.

### 🐛  Bug Fixes
- Update Document_Source_Code_in_Doxygen_Style.md file.

### 🚜  Changes
- mandate Summary section before final report schema [useReq] *(prompts)*
  Add REQ-043/REQ-044: every present-results step prints ## **Summary** (max 1024 UTF-8 chars) immediately before ## **Outcome** with identical canonical phrasing.; Update the shared present-results sentence in all 15 bundled prompts via one canonical replacement.; Verification: static-check clean (all checkers disabled); unittest discover tests: 7/7 OK; REFERENCES.md regeneration N/A (markdown-only src, tool reports no source files).
- exempt harness/cli system Markdown docs from Doxygen tags [useReq] *(templates)*
  REQUIREMENTS.md: add DES-009/DES-010 mandating an explicit exemption so SKILL/PROMPT files and BOOTSTRAP/IDENTITY/SOUL/USER/AGENTS.md require no Doxygen-style tags even when tracked as harness/cli sources.; Document_Source_Code_in_Doxygen_Style.md: add Section 8 scope exemption so agents neither require nor mandate Doxygen-like tags in exempted harness/cli agentic-flow system Markdown documents; executable code stays fully covered.; REFERENCES.md: refresh template line count and purpose to reflect the Section 8 exemption.
- exempt root README.md from title-start requirement [useReq] *(tests)*
  Add DES-008 exempting root README.md from the DES-006 title-start constraint and rescope DES-006 to bundled prompt/template documents under src/. Skip README.md in the title layout test while keeping its front-matter invariant. Unit suite: 7 passed, 0 failed via python3 -m unittest discover. references-generation reported no processable sources; src/ unchanged.

### 🎯  Cover Requirements
- fix release yml typo and extend renumber/fix validation [useReq] *(prompts)*
  REQ-018: fix Italian comment typo Effetua -> Effettua in release-markdown.yml.; RNB-STP-005: renumber.md validate step now cross-references the source code and verifies the SRS still reflects actual code behavior (True State), mirroring the canonical create.md validate step.; FIX-CTX-004: fix.md Behavior section now treats exact static-check no-source output as successful no-source completion.; Docs: WORKFLOW.md unchanged (no execution-model impact); REFERENCES.md regeneration completed as no-source.; Tests: python3 -m pytest tests -q -> 7 passed, 47 subtests passed, 0 failed.

## [0.10.0](https://github.com/Ogekuri/PI-Prompts/compare/v0.9.0..v0.10.0) - 2026-11-08
### 🐛  Bug Fixes
- Fix .gitignore file.
- .gitignore file.

### 🚜  Changes
- add unit-test outcome reporting and completion gate [useReq] *(prompts)*
  SRS 0.9.0: add REQ-041 (record executed unit-test command, pass/fail counts, failing tests, or N/A reason in the Verification Delta) and REQ-042 (terminate with exact workflow-specialized error string on persistent test failures); extend 1.3 test policy; apply both gates to change, cover, fix, implement, new, refactor verification steps.
- migrate release automation to Node24 [useReq] *(actions)*
  Add ACT-001..ACT-004 runtime requirements; SRS v0.8.0 now governs .github/workflows; Bump actions/checkout v4->v5 and softprops/action-gh-release v2->v3 (node24 runtimes); Keep mikepenz/release-changelog-builder-action v6 (node24); release behavior preserved; No Node20 fallback or transitional Node24-forcing variables present in automation; Add tests/test_release_workflow_runtime.py guarding the Node24 automation contract

### 📚  Documentation
- Update README.md file.

## [0.9.0](https://github.com/Ogekuri/PI-Prompts/compare/v0.8.0..v0.9.0) - 2026-10-09
### 🚜  Changes
- restrict %%CONTEXT_FILES%% token to Context Files section [useReq] *(prompts)*
  REQUIREMENTS: add REQ-039 token-placement ban and REQ-040 section-based
  phrasing; rewrite ICO-CTX-005 to cite the section; bump version to 0.7.0
  prompts: rewrite the Iteration and Context Economy no-re-read rule in all
  15 prompts to reference the `## Context Files` section, keeping the
  section byte-identical across prompts (ICO-CTX-002)
  docs: align WORKFLOW.md runtime note and REFERENCES.md surface summary

## [0.7.0](https://github.com/Ogekuri/PI-Prompts/compare/v0.6.0..v0.7.0) - 2026-10-05
### 🚜  Changes
- enforce exhaustive sentence-level README validation [useReq] *(readme)*
  REQUIREMENTS.md v0.6.0: extend RDM-CTX-005; add RDM-STP-008/009/010.; src/prompts/readme.md: enumerate all README sections in document order.; Validate every sentence against implementation evidence with fixed
  outcomes (CONFORMING/OUTDATED/UNSUPPORTED/NOT-ANALYZED-BY-DESIGN).
  Completeness gate blocks commit until full validation coverage.; REFERENCES.md: readme.md purpose row updated; WORKFLOW.md not impacted.
- BREAKING CHANGE: rename src/docs to src/templates and adapt SRS [useReq] *(templates)*
  Rename src/docs/ to src/templates/ preserving template contents (R100).; REQUIREMENTS.md v0.5.0: scope.paths, 1.5 rules, PRJ-002, 2.2 table, 3.1 tree.; tests: standalone-doc glob now src/templates/*.md (TST-047/TST-048 coverage kept).; WORKFLOW.md/REFERENCES.md: declaration paths updated to src/templates.; Pre-existing: unittest failures on REQUIREMENTS.md front matter (unrelated to rename);
  references-generation cannot process .md-only sources (unsupported extension filter).

## [0.6.0](https://github.com/Ogekuri/PI-Prompts/compare/v0.5.0..v0.6.0) - 2026-10-02
### 🚜  Changes
- add /req-refactor branch to analysis follow-up dispatch [useReq] *(analyze)*
  REQUIREMENTS.md: extend ANZ-STP-004 with the exact /req-refactor prompt
  text trigger (source-code-only modifications keeping requirements
  unchanged with improvement intent); restate ANZ-STP-005 as an
  if-and-only-if printing rule per follow-up command.
  analyze.md: add /req-refactor ELSE-IF branch to Step 2 classification
  (after /req-change, before ELSE) and bind the print rule to the
  identified trigger per command; workflow stays read-only.
  REFERENCES.md: update analyze.md purpose row to include /req-refactor.
- add conditional follow-up prompt step to analyze [useReq] *(prompts)*
  Requirements: split ANZ-STP-002 (analysis step) and add ANZ-STP-003..ANZ-STP-006
  defining the follow-up-dispatch step between analysis and present-results.
  analyze.md: new Step 2 generates the /req-fix prompt text when analysis finds
  behavior conflicting with requirements, or the /req-change prompt text when
  both source code and requirements need changes; the generated text is printed
  only when source-code or requirements modifications are required, never
  otherwise; former Present results step renumbered to Step 3.
  REFERENCES.md: aligned analyze.md resource purpose line.; Note: 2 pre-existing unit-test failures on canonical-docs front matter exist
  at HEAD and are unrelated to this change surface.

## [0.5.0](https://github.com/Ogekuri/PI-Prompts/compare/v0.4.0..v0.5.0) - 2026-07-09
### ⛰️  Features
- add Iteration and Context Economy compliance block to all prompts [useReq] *(prompts)*
  Add new ICO-CTX-001..011 requirements in SRS section 3.19 covering iteration minimization and context economy; Insert byte-identical ## Iteration and Context Economy chapter between Professional Personas and Absolute Rules in all 15 src/prompts/*.md; Update REQ-021/REQ-024 exception lists and glossary prefix for the new mandatory compliance block; Bump SRS version to 0.4.0

### 🐛  Bug Fixes
- Formatting fix.
- correct stale step cross-refs and inline canonical git read-only block *(prompts)*
  readme.md/fix.md/flowchart.md: fix stale 'Step 3'/'Step 4' cross-references to 'Step 1' (REQ-018); analyze.md/check.md: inline verbatim canonical git read-only restriction block from src/instructions/git_read-only.md (REQ-033)
  [useReq]
- Fix REFERENCES.md.
- Fix requirements.

### 🚜  Changes
- BREAKING CHANGE: rewrite Context Files description without CLI/runtime references [useReq] *(prompts)*
  Update REQ-035 to require exactly one %%CONTEXT_FILES%% placeholder at the injection point; Reframe REQ-036 to instruct the agent on authoritative pre-loaded context usage; Add REQ-038 forbidding %%CONTEXT_FILES%% token, runtime, and CLI mechanism references in the Context Files description prose; Rewrite the ## Context Files description in all 15 src/prompts/*.md to give clear content and usage guidance to the agent without referencing the prompt-generation CLI or the %%CONTEXT_FILES%% substitution mechanism
- append %%CONTEXT_FILES%% section to all prompts *(prompts)*
  Append an identical ## Context Files section as the last section of
  every bundled prompt under src/prompts, ending with the %%CONTEXT_FILES%%
  token as the final line for runtime context-file injection.
  Update REQ-002 to include %%CONTEXT_FILES%% in the rendered-token list
  and add REQ-165/REQ-166 covering the section and preamble contract.
  Refresh WORKFLOW.md and REFERENCES.md to document the new section. [useReq]

### 🎯  Cover Requirements
- Fix git grep wording and add Expert GitOps Engineer persona [useReq] *(prompts)*
  Replace grep with git grep in shell-safety contract across 15 prompts (REQ-030, REQ-031).
  Fix analyze.md allowed-git list to use git grep (ANZ-CTX-004).
  Add Expert GitOps Engineer persona to 11 prompts (CHG/COV/FIX/IMP/NEW/RFR/RCR/RNB/WFL/RDM/FCH-CTX).
  No requirements, tests, or runtime-model changes.
  Remaining REQ-027/RDM-CTX-001/FCH-CTX-001 (usage metadata) require /req-change (DES-006 conflict).

## [0.4.0](https://github.com/Ogekuri/PI-Prompts/compare/v0.3.0..v0.4.0) - 2026-07-08
### 🐛  Bug Fixes
- Update README.md file.

## [0.3.0](https://github.com/Ogekuri/PI-Prompts/compare/v0.2.0..v0.3.0) - 2026-07-08
### ⛰️  Features
- Add src/instructions/git_read-only.md file.

### 🐛  Bug Fixes
- Remove useReq support.
- Minor fixes.
- Fix ignore file.

### 🚜  Changes
- BREAKING CHANGE: remove YAML front matter from standalone docs [useReq] *(prompts)*
  update the SRS for title-first standalone Markdown documents; strip YAML front matter from bundled prompts and the requirements template; add unittest coverage for title-first and no-front-matter checks
- remove extra prompt frontmatter keys [useReq] *(prompts)*
  update REQ-163 and TST-047 for single-key prompt metadata; remove argument-hint and usage from all bundled prompt YAML headers; align WORKFLOW.md and REFERENCES.md with description-only front matter
- update usage routing metadata [useReq] *(prompts)*
  add REQ-163 and TST-047 for bundled prompt usage fields; rewrite src/prompts YAML usage guidance without the literal Do NOT select if syntax; refresh WORKFLOW.md and REFERENCES.md for front-matter routing metadata
- BREAKING CHANGE: remove standalone references prompt [useReq] *(prompts)*
  remove src/prompts/references.md; update prompt catalog and selection guidance; refresh requirements, workflow, and references docs
- rename summarize tool references [useReq] *(prompts)*
  Change-Id: useReq-20260424-01
  REQ-003 and REQ-162 now define canonical prompt tool naming and preserve the grep wording rule.
  Replaced references-generation with summarize in the bundled prompt workflows that instruct agents to regenerate REFERENCES.md.
  Verification: static-check reported no source files found in configured directories; no relevant tests exist in this repository.
- BREAKING CHANGE: rename find tools to search in prompts [useReq] *(prompts)*
  update REQUIREMENTS.md tool names for the breaking rename\n- update bundled prompts to reference only search/files-search\n- keep WORKFLOW.md and REFERENCES.md unchanged because no runtime source changed
- replace git grep references with grep [useReq] *(prompts)*
  REQ-003 TST-046\nUpdate bundled prompts in src/prompts by replacing every git grep reference with grep.\nKeep the change surface minimal and limited to prompt text plus aligned requirements metadata.
- centralize generic git guidance [useReq] *(prompts)*
  REQ-159 REQ-161 TST-002 TST-045\nMove shared GitOps persona and commit-safety rules into src/instructions/git_commit.md.\nRemove duplicated prompt-level GitOps persona text and generic repository-write commit rules from bundled prompts.
- rename git commit artifact and align docs [useReq] *(instructions)*
  rename src/instructions/commit.md to src/instructions/git_commit.md; add requirement coverage for src/instructions/git_read-only.md; align analyze/check prompts with the canonical git read-only restriction
- reserve %%PROMPT%% for commit type [useReq] *(commit)*
  add %%PROMPT%% to placeholder requirements; preserve runtime-reserved %%COMMIT%% and %%PROMPT%% tokens; align workflow and references docs with commit instruction
- rename %%COMMIT%% token and align steps [useReq] *(prompts)*
  rename the shared commit placeholder to %%COMMIT%% across prompts and docs; add the commit stage as the penultimate step in write.md and create.md; split analyze.md so Present results is explicit Step 2
- rename shared instruction directory [useReq] *(instructions)*
  update docs/REQUIREMENTS.md path references to src/instructions; rename src/istructions/commit.md to src/instructions/commit.md; refresh docs/WORKFLOW.md and docs/REFERENCES.md traceability
- externalize shared commit step [useReq] *(prompts)*
  Add src/istructions/commit.md as the canonical shared commit instruction.
  Replace inline commit steps with %%COMMIT%%% in commit-bearing prompts.
  Update docs requirements, workflow, and references for the shared commit placeholder.
- BREAKING CHANGE: remove worktree and preflight prompt steps [useReq] *(prompts)*
  drop standalone docs-check and Check GIT Status steps; remove worktree lifecycle and merge-management instructions; keep final commit and final git-status verification
- BREAKING CHANGE: remove prompt worktree and precheck steps [useReq] *(core)*
  Remove git-status and docs-check prompt steps.
  Drop worktree and merge-management instructions.
  Keep prompts limited to final commit generation.
  Update requirements, workflow, and references docs.
- replace template doc paths with %%TEMPLATE_PATH%% [useReq] *(prompts)*
  update requirements for placeholder token validation; replace literal .req/docs references in source prompts; refresh workflow and references docs
- prefer structured discovery over grep-first [useReq] *(prompts)*
  Add REQ-048 and update prompt toolkit plus verification wording to prefer find/files-find over default grep-first discovery. Refresh WORKFLOW and REFERENCES to match the new prompt behavior.

### ◀️  Revert
- Roll back branch to 074edecc (074edecc4300e14f953888b5356dda60a93b12e1).
- Roll back branch to d56327a5 (d56327a58f68f5ea3da48a8c6070be9cf1e47bf4).

## [0.2.0](https://github.com/Ogekuri/PI-Prompts/compare/v0.1.0..v0.2.0) - 2026-04-15
### 🐛  Bug Fixes
- Fix github workflow.

## [0.1.0](https://github.com/Ogekuri/PI-Prompts/releases/tag/v0.1.0) - 2026-04-15
### ⛰️  Features
- Reduce tool verbosity in prompts.
- Initial commit.

### 🐛  Bug Fixes
- Update documents.
- Revert to 0.0.0 version.

### 🚜  Changes
- migrate operations to tool capabilities [useReq] *(prompts)*
  update SRS shared operational requirements; replace migrated req transport literals across prompts; refresh workflow, references, and README wording

### 📚  Documentation
- Update README.md.


# History

- \[0.1.0\]: https://github.com/Ogekuri/PI-Prompts/releases/tag/v0.1.0
- \[0.2.0\]: https://github.com/Ogekuri/PI-Prompts/releases/tag/v0.2.0
- \[0.3.0\]: https://github.com/Ogekuri/PI-Prompts/releases/tag/v0.3.0
- \[0.4.0\]: https://github.com/Ogekuri/PI-Prompts/releases/tag/v0.4.0
- \[0.5.0\]: https://github.com/Ogekuri/PI-Prompts/releases/tag/v0.5.0
- \[0.6.0\]: https://github.com/Ogekuri/PI-Prompts/releases/tag/v0.6.0
- \[0.7.0\]: https://github.com/Ogekuri/PI-Prompts/releases/tag/v0.7.0
- \[0.8.0\]: https://github.com/Ogekuri/PI-Prompts/releases/tag/v0.8.0
- \[0.9.0\]: https://github.com/Ogekuri/PI-Prompts/releases/tag/v0.9.0
- \[0.10.0\]: https://github.com/Ogekuri/PI-Prompts/releases/tag/v0.10.0
- \[0.11.0\]: https://github.com/Ogekuri/PI-Prompts/releases/tag/v0.11.0
- \[0.12.0\]: https://github.com/Ogekuri/PI-Prompts/releases/tag/v0.12.0
- \[0.13.0\]: https://github.com/Ogekuri/PI-Prompts/releases/tag/v0.13.0
- \[0.14.0\]: https://github.com/Ogekuri/PI-Prompts/releases/tag/v0.14.0
- \[0.16.0\]: https://github.com/Ogekuri/PI-Prompts/releases/tag/v0.16.0
- \[0.17.0\]: https://github.com/Ogekuri/PI-Prompts/releases/tag/v0.17.0
- \[0.18.0\]: https://github.com/Ogekuri/PI-Prompts/releases/tag/v0.18.0
- \[0.18.1\]: https://github.com/Ogekuri/PI-Prompts/releases/tag/v0.18.1

[0.1.0]: https://github.com/Ogekuri/PI-Prompts/releases/tag/v0.1.0
[0.2.0]: https://github.com/Ogekuri/PI-Prompts/compare/v0.1.0..v0.2.0
[0.3.0]: https://github.com/Ogekuri/PI-Prompts/compare/v0.2.0..v0.3.0
[0.4.0]: https://github.com/Ogekuri/PI-Prompts/compare/v0.3.0..v0.4.0
[0.5.0]: https://github.com/Ogekuri/PI-Prompts/compare/v0.4.0..v0.5.0
[0.6.0]: https://github.com/Ogekuri/PI-Prompts/compare/v0.5.0..v0.6.0
[0.7.0]: https://github.com/Ogekuri/PI-Prompts/compare/v0.6.0..v0.7.0
[0.8.0]: https://github.com/Ogekuri/PI-Prompts/compare/v0.7.0..v0.8.0
[0.9.0]: https://github.com/Ogekuri/PI-Prompts/compare/v0.8.0..v0.9.0
[0.10.0]: https://github.com/Ogekuri/PI-Prompts/compare/v0.9.0..v0.10.0
[0.11.0]: https://github.com/Ogekuri/PI-Prompts/compare/v0.10.0..v0.11.0
[0.12.0]: https://github.com/Ogekuri/PI-Prompts/compare/v0.11.0..v0.12.0
[0.13.0]: https://github.com/Ogekuri/PI-Prompts/compare/v0.12.0..v0.13.0
[0.14.0]: https://github.com/Ogekuri/PI-Prompts/compare/v0.13.0..v0.14.0
[0.16.0]: https://github.com/Ogekuri/PI-Prompts/compare/v0.14.0..v0.16.0
[0.17.0]: https://github.com/Ogekuri/PI-Prompts/compare/v0.16.0..v0.17.0
[0.18.0]: https://github.com/Ogekuri/PI-Prompts/compare/v0.17.0..v0.18.0
[0.18.1]: https://github.com/Ogekuri/PI-Prompts/compare/v0.18.0..v0.18.1
