#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
COVERAGE_SCRIPT="${REPO_ROOT}/tests/fafafa.core.simd/check_intrinsics_coverage.py"

fail() {
  echo "[FAIL] $*" >&2
  exit 1
}

if [[ ! -f "${COVERAGE_SCRIPT}" ]]; then
  fail "missing coverage script: ${COVERAGE_SCRIPT}"
fi

DEFAULT_JSON="$(python3 "${COVERAGE_SCRIPT}" --json)"
REQUIRED_JSON="$(python3 "${COVERAGE_SCRIPT}" --json --require-nonx86-experimental)"

python3 - "${DEFAULT_JSON}" "${REQUIRED_JSON}" <<'PY'
import json
import sys

default = json.loads(sys.argv[1])
required = json.loads(sys.argv[2])
targets = {"neon", "rvv", "sve", "sve2", "lasx"}

def index_by_name(payload):
    return {item["module"]: item for item in payload["results"]}

default_map = index_by_name(default)
required_map = index_by_name(required)

for module in targets:
    if module not in default_map:
        raise SystemExit(f"missing module in default report: {module}")
    if module not in required_map:
        raise SystemExit(f"missing module in required report: {module}")

    default_item = default_map[module]
    required_item = required_map[module]

    if default_item["test_mode"] != "assert_label":
        raise SystemExit(f"default test_mode mismatch for {module}: {default_item['test_mode']}")
    if required_item["test_mode"] != "assert_label":
        raise SystemExit(f"required test_mode mismatch for {module}: {required_item['test_mode']}")

    if default_item["required"]:
        raise SystemExit(f"default mode should keep {module} optional")
    if not required_item["required"]:
        raise SystemExit(f"require flag should make {module} required")

    if default_item["tested_count"] == 0:
        raise SystemExit(f"default mode should discover assert-label mappings for {module}")
    if required_item["tested_count"] == 0:
        raise SystemExit(f"required mode should discover assert-label mappings for {module}")

print("[PASS] SIMD intrinsics non-x86 coverage required-mode toggle verified")
PY
