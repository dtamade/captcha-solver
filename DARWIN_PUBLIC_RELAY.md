# SIMD Darwin Public Relay Snapshot

- Source repo origin: https://github.com/dtamade/fafafa.core
- Source ref: codex/simd-mainline-integration-20260503-frontier
- Source head sha: 8c330f1ba2b24922a8af2e0e12739a1bcd35f78f
- This snapshot contains the committed source tree, not only build artifacts.
- If the source repo is private, pushing this snapshot to a public relay repo will disclose source code.

## Recommended Flow

1. Push this snapshot to a public GitHub repository only after confirming publication is acceptable.
2. In that public repository, run `.github/workflows/simd-macos-runtime-evidence.yml`.
3. Record the workflow run id.
4. Back in the private/source repo, import the artifacts with:

```bash
SIMD_DARWIN_EVIDENCE_REPO=<owner/public-repo> \
FAFAFA_BUILD_MODE=Release \
bash tests/fafafa.core.simd/BuildOrTest.sh darwin-evidence-via-gh SIMD-DARWIN-YYYYMMDD-001 <run-id>
```

The private/source repo helper will verify that the downloaded Darwin evidence
still declares source_head_sha=8c330f1ba2b24922a8af2e0e12739a1bcd35f78f before accepting it.
