# Nature Frontiers SA — AI-Generated African Wildlife Education

This fork is being adapted for one project only: source-backed, AI-generated African wildlife education for the **Nature Frontiers SA Facebook Page**, scheduled through **Buffer only**.

## Controlling project rules

Read these files before making changes:

1. [Standing agent instructions](AGENTS.md)
2. [Controlling production rules](docs/PRODUCTION_RULES.md)
3. [Architecture decision and verified blockers](docs/ARCHITECTURE_DECISION_AI_WILDLIFE.md)
4. [Current integration status](docs/INTEGRATION_STATUS.md)

## Required publishing cadence

- **Daily:** 3 × 15-second, 9:16 Reels.
- **Daily:** 2 high-value educational African wildlife image posts.
- **Weekly:** 1 × 8-minute, 16:9 landscape documentary.

Facebook is the only destination. Buffer is the only scheduler/publisher. YouTube and all other social destinations are excluded from this project.

## Editorial and factual safeguards

- Wildlife biology and behaviour must be supported by recorded, reliable sources.
- AI-generated scenes are visual reconstructions, not evidence that a particular real-world encounter occurred.
- Every realistic AI-generated asset must be clearly disclosed.
- Human review of species, habitat, anatomy, behaviour, claims, captions and policy compliance is mandatory.
- All packages remain approval-required until a human approves them.
- Preserve approved final masters in Google Drive. Delete temporary working renders only after Drive archival and successful Facebook publication are verified.

## Budget and execution constraints

The standing preference is zero cost, no paid hosting, no Google Cloud, and no local downloads or software/model installations. Do not assume that an open-source project, free trial, or free signup credit provides free hosted execution at the required production volume.

The existing AI Content Studio codebase is local-first and requires a runtime. This repository is not itself a hosted AI video generator. Until a compliant hosted media-generation, rendering and Drive-archive path is verified, do not claim that end-to-end production automation is ready.

## Current engineering scope

Reusable security, research, script validation, provenance, approval and fail-closed checks may be retained where they meet the controlling rules. The previous local footage-only workflow is legacy and is not the active AI-generation architecture.

The publishing UI and backend are scoped to Facebook/Buffer. The app currently has no active Buffer publishing integration; the UI therefore remains read-only and scheduling-disabled. No post is published by this repository.

## Verification

CI runs backend tests, frontend lint/build, and npm security audits. Passing tests establish code behaviour only; they do not prove generated-media quality, scientific accuracy, rights, Drive archival, or successful Facebook publication.
