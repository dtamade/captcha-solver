#!/usr/bin/env bash
set -euo pipefail

skip_unless_wine_cmd_usable() {
  local aSkipReason
  local LProbeOutput
  local LProbeRc

  aSkipReason="${1:-Windows wine smoke}"

  if ! command -v wine >/dev/null 2>&1; then
    echo "[SKIP] wine not found; skip ${aSkipReason}"
    return 1
  fi

  set +e
  LProbeOutput="$(wine cmd /c exit 0 2>&1)"
  LProbeRc=$?
  set -e

  if [[ ${LProbeRc} -ne 0 ]]; then
    if [[ -n "${LProbeOutput}" ]]; then
      printf '[SKIP] wine runtime unusable rc=%s; skip %s\n' "${LProbeRc}" "${aSkipReason}"
      printf '%s\n' "${LProbeOutput}"
    else
      printf '[SKIP] wine runtime unusable rc=%s; skip %s\n' "${LProbeRc}" "${aSkipReason}"
    fi
    return 1
  fi

  return 0
}
