#!/usr/bin/env bash
# -*- coding: utf-8 -*-

#/**
# * @file build.sh
# * @brief Release build and verification script invoked by galias during releases.
# * @details Rebuilds all generated Markdown prompts from blueprints/partials,
# *          regenerates the root `pi-prompts-contract.json` manifest with the
# *          bumped promptVersion and SHA-256 digests, verifies zero drift and
# *          manifest integrity offline, and runs the full unit test suite so
# *          any mismatch aborts the release before git amend/tag.
# * @satisfies DES-023, DES-025, REQ-133, REQ-134, REQ-135
# */

set -Eeuo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
PROJECT_ROOT="$(cd -- "${SCRIPT_DIR}/.." && pwd -P)"

cd -- "${PROJECT_ROOT}"

python3 -B "${PROJECT_ROOT}/scripts/build_prompts.py" --build --contract
python3 -B "${PROJECT_ROOT}/scripts/build_prompts.py" --check --check-contract
python3 -B -m unittest discover -s "${PROJECT_ROOT}/tests" -t "${PROJECT_ROOT}/tests" -v
