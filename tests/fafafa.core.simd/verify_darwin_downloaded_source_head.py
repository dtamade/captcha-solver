#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path
import sys


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Verify that downloaded Darwin evidence trees agree on a single "
            "source head and optionally match an expected source head."
        )
    )
    parser.add_argument("--root", required=True, help="Root directory to scan")
    parser.add_argument(
        "--expected-head",
        default="",
        help="Expected source_head_sha/git_commit. Empty disables exact-match check.",
    )
    parser.add_argument(
        "--summary-line",
        action="store_true",
        help="Print a single summary line after successful verification.",
    )
    return parser.parse_args()


def load_revision(path: Path) -> dict[str, str]:
    data: dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        if "=" not in raw_line:
            continue
        key, value = raw_line.split("=", 1)
        data[key.strip()] = value.strip()
    return data


def main() -> int:
    args = parse_args()
    root = Path(args.root)
    expected = args.expected_head.strip().lower()

    records: list[dict[str, str]] = []
    for path in sorted(root.rglob("source_revision.txt")):
      try:
          data = load_revision(path)
      except Exception as exc:
          print(f"[DARWIN-EVIDENCE-GH] failed to read {path}: {exc}")
          return 1

      head = (data.get("source_head_sha") or data.get("git_commit") or "").strip().lower()
      records.append(
          {
              "path": str(path),
              "head": head,
              "repo": data.get("source_repo_origin", "").strip(),
              "ref": data.get("source_ref", "").strip() or data.get("git_ref_hint", "").strip(),
          }
      )

    if not records:
        print(f"[DARWIN-EVIDENCE-GH] no source_revision.txt found under {root}")
        return 1

    heads = sorted({row["head"] for row in records if row["head"]})
    if len(heads) != 1:
        print("[DARWIN-EVIDENCE-GH] downloaded evidence does not agree on source head:")
        for row in records:
            print(
                f"  - {row['path']}: "
                f"head={row['head'] or 'missing'} "
                f"repo={row['repo'] or 'n/a'} "
                f"ref={row['ref'] or 'n/a'}"
            )
        return 1

    actual = heads[0]
    if expected and actual != expected:
        print(f"[DARWIN-EVIDENCE-GH] source head mismatch: expected={expected} actual={actual}")
        for row in records:
            print(
                f"  - {row['path']}: "
                f"repo={row['repo'] or 'n/a'} "
                f"ref={row['ref'] or 'n/a'}"
            )
        return 1

    for row in records:
        print(
            f"[DARWIN-EVIDENCE-GH] source revision: {row['path']} "
            f"repo={row['repo'] or 'n/a'} ref={row['ref'] or 'n/a'}"
        )
    print(f"[DARWIN-EVIDENCE-GH] source head verified: {actual}")
    if args.summary_line:
        print(
            "DARWIN_SOURCE_HEAD_SUMMARY "
            f"records={len(records)} actual={actual} expected={expected or '-'} status=ok"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
