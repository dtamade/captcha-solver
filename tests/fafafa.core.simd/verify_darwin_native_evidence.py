#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable

EXPECTED_ARCH_SUITES = {
    "x86_64": "TTestCase_DirectDispatch",
    "aarch64": "TTestCase_NonX86BackendParity,TTestCase_NonX86IEEE754",
}
DIR_PATTERN = re.compile(r"^evidence-darwin-native-(x86_64|aarch64)-\d{8}-\d{6}$")
HEADER_PATTERN = re.compile(
    r"^# SIMD Darwin Native Evidence \((x86_64|aarch64)-darwin / (\d{8}-\d{6})\)$",
    re.MULTILINE,
)


@dataclass
class EvidenceResult:
    arch: str
    ok: bool
    directory: str
    summary: str
    environment: str
    toolchain: str
    revision: str
    target_triplet: str = ""
    build_mode: str = ""
    runner_kind: str = ""
    detail: str = ""


def failed_result(arch: str, detail: str) -> EvidenceResult:
    return EvidenceResult(
        arch=arch,
        ok=False,
        directory="",
        summary="",
        environment="",
        toolchain="",
        revision="",
        detail=detail,
    )


def parse_env_file(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip()
    return values


def latest_evidence_dir(root: Path, arch: str) -> Path:
    matches = [
        candidate
        for candidate in root.iterdir()
        if candidate.is_dir()
        and DIR_PATTERN.match(candidate.name)
        and candidate.name.startswith(f"evidence-darwin-native-{arch}-")
    ]
    if not matches:
        raise FileNotFoundError(f"missing darwin native evidence directory for arch={arch} under {root}")
    return sorted(matches, key=lambda item: item.name)[-1]


def require_contains(text: str, fragment: str, detail: str) -> None:
    if fragment not in text:
        raise AssertionError(detail)


def count_contains(text: str, fragment: str, minimum: int, detail: str) -> None:
    count = text.count(fragment)
    if count < minimum:
        raise AssertionError(f"{detail}; found={count}, need>={minimum}")


def require_summary_shape(summary: str, evidence_dir: Path, arch: str) -> None:
    match = HEADER_PATTERN.search(summary)
    if not match:
        raise AssertionError("summary header missing or invalid")
    header_arch = match.group(1)
    header_stamp = match.group(2)
    parts = evidence_dir.name.split("-")
    dir_arch = parts[3]
    dir_stamp = f"{parts[4]}-{parts[5]}"
    if header_arch != arch or dir_arch != arch:
        raise AssertionError(
            f"arch mismatch: header={header_arch}, directory={dir_arch}, expected={arch}"
        )
    if header_stamp != dir_stamp:
        raise AssertionError(f"summary stamp mismatch: header={header_stamp}, directory={dir_stamp}")


def verify_arch(root: Path, arch: str) -> EvidenceResult:
    try:
        evidence_dir = latest_evidence_dir(root, arch)
    except FileNotFoundError as exc:
        raise FileNotFoundError(f"arch={arch} root={root}: {exc}") from exc

    summary_path = evidence_dir / "summary.md"
    env_path = evidence_dir / "environment.txt"
    toolchain_path = evidence_dir / "toolchain.txt"
    revision_path = evidence_dir / "source_revision.txt"

    try:
        if not summary_path.is_file():
            raise FileNotFoundError(f"missing summary.md in {evidence_dir}")
        if not env_path.is_file():
            raise FileNotFoundError(f"missing environment.txt in {evidence_dir}")
        if not toolchain_path.is_file():
            raise FileNotFoundError(f"missing toolchain.txt in {evidence_dir}")
        if not revision_path.is_file():
            raise FileNotFoundError(f"missing source_revision.txt in {evidence_dir}")

        summary = summary_path.read_text(encoding="utf-8")
        env = parse_env_file(env_path)
        toolchain = toolchain_path.read_text(encoding="utf-8")
        revision = revision_path.read_text(encoding="utf-8")

        target_triplet = env.get("target_triplet", "")
        build_mode = env.get("fa_build_mode", "")
        runner_kind = env.get("runner_kind", "")
        arch_suite = env.get("arch_suite", "")
        host_arch = env.get("host_arch", "")

        require_summary_shape(summary, evidence_dir, arch)
        require_contains(summary, f"- Target: {arch}-darwin", "summary target mismatch")
        require_contains(summary, f"- Arch Suite: {EXPECTED_ARCH_SUITES[arch]}", "summary arch suite mismatch")
        require_contains(summary, "## Toolchain", "summary missing toolchain section")
        require_contains(summary, "## Source Revision", "summary missing source revision section")
        require_contains(summary, "## SIMD list suites", "summary missing list suites section")
        require_contains(summary, "## SIMD core", "summary missing simd core section")
        require_contains(summary, "## SIMD arch specific", "summary missing arch-specific section")
        require_contains(summary, "## CPUInfo check", "summary missing cpuinfo check section")
        require_contains(summary, "## CPUInfo platform", "summary missing cpuinfo platform section")
        require_contains(summary, "## CPUInfo lazy", "summary missing cpuinfo lazy section")
        require_contains(summary, "## Public ABI", "summary missing public ABI section")
        count_contains(summary, "[BUILD] OK", 6, "summary missing build ok markers")
        count_contains(summary, "[TEST] OK", 5, "summary missing test ok markers")
        count_contains(summary, "[LEAK] OK", 5, "summary missing leak ok markers")
        require_contains(summary, "[EXPORT] OK", "summary missing export ok marker")

        if host_arch != arch:
            raise AssertionError(f"host_arch mismatch: expect {arch}, got {host_arch or '<empty>'}")
        if target_triplet != f"{arch}-darwin":
            raise AssertionError(
                f"target_triplet mismatch: expect {arch}-darwin, got {target_triplet or '<empty>'}"
            )
        if build_mode != "Release":
            raise AssertionError(f"fa_build_mode mismatch: expect Release, got {build_mode or '<empty>'}")
        if runner_kind != "canonical":
            raise AssertionError(f"runner_kind mismatch: expect canonical, got {runner_kind or '<empty>'}")
        if arch_suite != EXPECTED_ARCH_SUITES[arch]:
            raise AssertionError(
                f"arch_suite mismatch: expect {EXPECTED_ARCH_SUITES[arch]}, got {arch_suite or '<empty>'}"
            )
        require_contains(toolchain, "sw_vers:", "toolchain missing sw_vers section")
        require_contains(toolchain, "fpc-version:", "toolchain missing fpc-version")
        require_contains(revision, "git_commit=", "source revision missing git_commit")
    except (AssertionError, FileNotFoundError) as exc:
        raise type(exc)(
            f"arch={arch} directory={evidence_dir} summary={summary_path} environment={env_path}: {exc}"
        ) from exc

    return EvidenceResult(
        arch=arch,
        ok=True,
        directory=str(evidence_dir),
        summary=str(summary_path),
        environment=str(env_path),
        toolchain=str(toolchain_path),
        revision=str(revision_path),
        target_triplet=target_triplet,
        build_mode=build_mode,
        runner_kind=runner_kind,
        detail="ok",
    )


def render_summary(results: Iterable[EvidenceResult]) -> str:
    result_list = list(results)
    ok_count = sum(1 for item in result_list if item.ok)
    arch_part = ",".join(item.arch for item in result_list)
    status = "ok" if ok_count == len(result_list) else "fail"
    return (
        "DARWIN_NATIVE_EVIDENCE_SUMMARY "
        f"arches={arch_part} "
        f"ok={ok_count} "
        f"total={len(result_list)} "
        f"status={status}"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify Darwin native SIMD evidence summaries/logs")
    parser.add_argument("--root", default="tests/fafafa.core.simd/logs")
    parser.add_argument("--arch", choices=["all", "x86_64", "aarch64"], default="all")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--summary-line", action="store_true")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    arches = ["x86_64", "aarch64"] if args.arch == "all" else [args.arch]
    results: list[EvidenceResult] = []

    try:
        for arch in arches:
            result = verify_arch(root, arch)
            results.append(result)
            if not args.json:
                print(f"[DARWIN-NATIVE-EVIDENCE] arch={arch}")
                print(f"  - directory:      {result.directory}")
                print(f"  - summary:        {result.summary}")
                print(f"  - environment:    {result.environment}")
                print(f"  - toolchain:      {result.toolchain}")
                print(f"  - source_revision:{result.revision}")
                print(f"  - target_triplet: {result.target_triplet}")
                print(f"  - runner_kind:    {result.runner_kind}")
                print(f"  - build_mode:     {result.build_mode}")
        if args.json:
            print(json.dumps([asdict(item) for item in results], ensure_ascii=False, sort_keys=True))
        else:
            print("[DARWIN-NATIVE-EVIDENCE] OK")
        if args.summary_line:
            print(render_summary(results))
        return 0
    except (AssertionError, FileNotFoundError) as exc:
        failed_results = list(results)
        if len(results) < len(arches):
            failed_results.append(failed_result(arches[len(results)], str(exc)))
        for arch in arches[len(failed_results):]:
            failed_results.append(failed_result(arch, "not-run"))
        if args.json:
            print(
                json.dumps(
                    {
                        "ok": False,
                        "root": str(root),
                        "arch": args.arch,
                        "error": str(exc),
                        "results": [asdict(item) for item in failed_results],
                    },
                    ensure_ascii=False,
                    sort_keys=True,
                )
            )
        else:
            print(f"[DARWIN-NATIVE-EVIDENCE] FAILED: {exc}")
        if args.summary_line:
            print(render_summary(failed_results))
        return 1


if __name__ == "__main__":
    sys.exit(main())
