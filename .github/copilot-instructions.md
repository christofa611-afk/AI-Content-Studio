# Copilot code review instructions

Review this repository as a safety-critical wildlife documentary automation system. Review only; do not make changes or approve the pull request on behalf of a human.

## Project invariants

- Facebook is the only publishing destination. Buffer is the only scheduler/publisher. YouTube is explicitly out of scope.
- Preserve the five-beat documentary structure and the three-column script format (timestamp, visual cue, spoken narration).
- Production targets are one weekly 8-minute 16:9 documentary, three daily 15-second 9:16 Reels, and two daily educational wildlife image posts.
- Wildlife biology, species identity, habitat, behavior, and narration claims must be source-backed and factually reviewable.
- AI-generated wildlife imagery/video must be clearly disclosed as reconstruction and must never be represented as observed or documentary evidence.
- Human approval is mandatory before any publication or scheduling.
- Fail closed when provenance, rights, factual review, asset validation, approval, archive, or publication-receipt checks are missing or invalid.
- No paid services, paid hosting, Google Cloud, local installation requirements, or unapproved architecture changes. Do not introduce a cost-bearing dependency or service.
- Do not delete temporary or source assets until the approved final master is archived in Google Drive and successful Facebook publication is independently verified.
- Never introduce a publishing path that bypasses Buffer, human approval, rights checks, or archive verification.

## Review priorities

1. Identify security vulnerabilities, credential exposure, unsafe logging, injection risks, path traversal, SSRF, and untrusted-input handling defects.
2. Check authorization boundaries, approval-record integrity, replay protection, idempotency, and fail-closed behavior.
3. Trace the full asset lifecycle: source/provenance, rights, factual review, validation, approved master, Drive archive, Buffer handoff, and verifiable Facebook publication receipt.
4. Check that generated reconstructions are labeled and cannot be mistaken for observed wildlife footage.
5. Verify that schedule limits, aspect ratios, durations, narration word limits, and five-beat structure are enforced where applicable.
6. Check tests for meaningful negative cases and bypass attempts; do not treat mocked integrations as proof of live provider connectivity.
7. Flag claims of free entitlement, provider capacity, archive completion, publication, or production readiness unless supported by verifiable evidence.
8. Preserve existing architecture and compatibility behavior unless a concrete defect requires a narrowly scoped change.

## Review response

Report only actionable findings with severity, file/line references, impact, and a concrete remediation. Distinguish confirmed defects from assumptions and missing external evidence. Do not claim that a check passed unless its execution result is visible. A Copilot review is advisory and does not replace independent human approval.
