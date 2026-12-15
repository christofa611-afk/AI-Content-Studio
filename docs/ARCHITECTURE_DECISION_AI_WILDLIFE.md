# Architecture Decision — AI-Generated African Wildlife Production

**Date:** 14 December 2026  
**Status:** Decision recorded; end-to-end production implementation blocked pending a compliant execution path.  
**Applies to:** The Facebook wildlife education project in this fork.

## Decision

The previous local-first/self-hosted media architecture is **not the production architecture for this project**.

Do not use the local-only Kokoro TTS MCP servers, local FFmpeg MCP servers, local model downloads, local Ollama, local Python/Node installation, or a locally hosted AI Content Studio runtime as the production execution path while the user's constraints remain unchanged.

The controlling target is a managed/browser-based or otherwise hosted execution path that can perform AI wildlife video generation, narration, rendering, Google Drive archival, Buffer scheduling to Facebook, publication verification, and safe temporary-file cleanup without local installation, a separately created/standard Google Cloud project, paid hosting, or subscription spend. The user has since explicitly approved Google's automatically managed Apps Script default project as a narrow exception for the Google Drive archive bridge only.

## Why the previous architecture is incompatible

| Requirement | Existing approach | Decision |
|---|---|---|
| No local installation/downloads | AI Content Studio, Kokoro MCP, and FFmpeg MCP require local runtimes, dependencies, models, binaries, or local media paths | Reject as production runtime |
| No Google Cloud | Standard Drive API automation generally needs a configured Google Cloud project/OAuth application or another verified integration | No Drive automation claim until a compliant route is demonstrated |
| Zero-budget AI video generation | AI Content Studio's free local visual route is graphics/motion; photorealistic video generation depends on external services or unverified quotas | No claim of unlimited free photorealistic generation |
| Browser/cloud processing | A free editor may be acceptable, but its automation, free quota, export rights, and retention must be verified | Candidate only after verification |
| Facebook + Buffer only | Upstream application contains unrelated YouTube and other-channel workflows | Keep those workflows disabled and out of this project's execution path |
| Google Drive archive + cleanup | A restricted Apps Script bridge is implemented and the user has deployed the web app using Google's automatically managed default project. The authenticated health check and real archive upload remain unverified. | Block automatic cleanup until proven |

## Resolved incompatibility

The conflict is resolved at the architecture decision level: **the local/self-hosted MCP approach is rejected for this project**, and the current repository is retained as a source of reusable specifications, factual/script validation, provenance, approval logic, and tests—not treated as a hosted media-generation service.

This does **not** mean that a compliant end-to-end cloud production service has already been found. No verified service combination currently proves all required capabilities at zero cost and without local installation or Google Cloud. Therefore, automatic media production, Drive transfer, Buffer scheduling, publishing, and cleanup remain blocked. Do not build a fake integration or silently relax the user's constraints to make a demo pass.

## Conditions to reopen implementation

A proposed service path must be checked against every item below before code is written or accounts are connected:

1. Generate original, realistic AI wildlife video in both 16:9 and 9:16 at the required duration and cadence.
2. Provide narration and reliable rendering without a local runtime.
3. Have a genuinely usable free allowance sufficient for the proposed workload; disclose quota limits and reset periods.
4. Permit automated export and temporary processing without paid hosting or a Google Cloud project.
5. Archive final approved masters and production records to Google Drive through an available, verified integration that does not violate the no-Google-Cloud constraint.
6. Schedule and publish only to Facebook through Buffer, within the actual connected account's queue and API limits.
7. Confirm successful Facebook publication and Drive archival before deleting temporary working files.
8. Support human approval, AI disclosure, factual/source records, and the content rules in `PRODUCTION_RULES.md`.

If any condition fails, record the specific blocker and stop. Do not introduce paid services, local installations, YouTube, or unapproved account connections as workarounds.

## Existing branch and PR reconciliation

The existing draft PR #1 was built around genuine source footage, original untouched photographs, a two-Reel daily package, and local FFmpeg assembly. Those constraints conflict with the current controlling brief's AI-generated visuals, three daily Reels, and two educational image posts.

The new `AGENTS.md` and `docs/PRODUCTION_RULES.md` files establish the current controlling direction. The old implementation must not be treated as compliant merely because its tests pass. Reconcile its validators and tests against the new brief in a separate, reviewable change before changing production code. Preserve compatible security, research, five-beat scripting, provenance, approval, and non-destructive cleanup work.

## Explicit non-actions

This decision does not authorize or claim:
- Installation of MCP servers or local software.
- Account or credential connection.
- Google Drive or Buffer integration.
- AI media generation or rendering.
- Uploading, scheduling, publishing, deployment, merge, or deletion.
- Passing tests or real-media validation that have not actually run.


## Updated provider assessment — 14 December 2026

The earlier decision to reject local MCP execution remains in force. New research identifies a possible hosted execution route, but not a fully verified end-to-end production system:

- Agnes AI publishes a hosted `agnes-video-v2.0` endpoint and a free/default user class at 1 actual request/minute. The published 500 video-seconds/day quota is associated with paid Token Plan subscriptions; the free/default class has no published daily video-seconds allowance in the reviewed catalog. Treat it as a test candidate only until the account console confirms sustained free output capacity.
- Standard GitHub Actions runners are free for public repositories and can provide ephemeral cloud processing without local installation. They do not provide persistent storage.
- Make Free has a 5 MB file-size ceiling and 512 MB/month data transfer. Even if its built-in Google sign-in works without a custom OAuth client, this is not a verified high-quality final MP4 archive route.
- Buffer's free API supports Facebook, including Facebook Reel post metadata, and its upload service accepts large video files from a server. A guarded Buffer client and mock tests have been added, but no API key is connected and no live post has been created.

Therefore the architecture is now: **Agnes free/default (candidate) → public GitHub Actions ephemeral processor (candidate) → Drive archive (blocked) → Buffer Facebook drafts/scheduling (client code present; live connection blocked)**. Do not enable the production workflow until the free AI quota and a full-size Drive archive path are verified. The user must not be charged or asked to create a Google Cloud project under the current brief.


## Approved Apps Script exception — 15 December 2026

The user explicitly approved Google's automatically managed Apps Script default Cloud project for the Google Drive archive bridge, subject to these conditions: no project created manually by the assistant, no standard Cloud project, no billing account, no paid API or hosting, and strict access to one designated archive folder. The bridge source is in `integrations/google_drive_apps_script/`; its Python resumable-upload client is in `server/core/google_drive_archive.py`. This approval does not authorize deployment, account access, upload, publication, or deletion. The user-side default Apps Script project has been created, authorized, and deployed. Live connection and archive verification remain required. Google free quotas and Drive storage are finite; the bridge must stop on unknown capacity, insufficient space, or quota/API errors.
