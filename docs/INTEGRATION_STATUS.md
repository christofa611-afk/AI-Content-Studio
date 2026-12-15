# Integration verification status

**Last checked:** 15 December 2026.  
**Branch:** `fix/security-ci-wildlife-preflight`.

## 1. Code reconciliation

- The prior wildlife path is source-footage based: it requires local media files, original still photographs, manifests, and FFmpeg assembly.
- That path is not the controlling production route for the current AI-generated brief.
- `server/core/ai_wildlife_contract.py` now adds a separate fail-closed contract for the requested AI-generated cadence, source-backed claims, AI disclosure, human review, Facebook-only/Buffer-only destination, Drive master retention, and delayed cleanup.
- `server/core/agnes_video.py` adds a hosted Agnes AI video adapter using the documented free/default model endpoint. Its tests are mocked; no real API key or generation call has been used.
- `server/core/buffer_facebook.py` adds Buffer media upload and Facebook draft creation. Its scheduling method now fails closed because the repository has no trusted human-approval store or independent Drive archive verifier. Its tests are mocked; no live Buffer API key is connected.
- Legacy footage/photo validators remain available for their existing tests and are not evidence that the new AI media path exists.
- All YouTube publishing routes, OAuth routes, the URL downloader, and the yt-dlp dependency have been removed or disabled. The remaining URL-based clipper/director routes are not mounted. The old stock/paid renderer fails closed; the Pixabay B-roll tool and stock B-roll overlay path have been removed. Packaging, retention and publishing tools are scoped to Facebook/Buffer.
- This reconciliation is a policy/validation layer only; it does not generate or render media.

## 2. Free hosted AI video generation

**Status: PROVIDER CANDIDATE FOUND; SUSTAINABLE FREE QUOTA NOT VERIFIED.**

The official Agnes AI catalog lists hosted text-to-video model `agnes-video-v2.0` and a Free/default access class limited to 1 actual video request per minute. The published 500 generated-video-seconds/day quota belongs to its paid Token Plan; the Free/default class has no published daily output-seconds allowance in the reviewed catalog. This project needs at least 795 generated-video seconds/week before retries. Agnes is therefore a valid candidate for a controlled account-level test, but not yet a verified production-capacity solution. No API key was created or connected and no generation API was called.

Public GitHub Actions standard runners are free and unlimited for public repositories, making an ephemeral cloud processing runner a viable candidate. This does not provide persistent media storage or Drive archiving. See `docs/PROVIDER_AND_STORAGE_EVALUATION.md`.

## 3. Google Drive automation

**Status: USER DEPLOYED APPS SCRIPT WEB APP; LIVE CONNECTION CHECK STILL PENDING.**

The user explicitly approved Google's automatically managed Apps Script default Cloud project for this Drive-only bridge, with no standard Cloud project, billing account, paid API, or paid hosting. No project is created manually by the assistant.

Added to the current PR branch:
- `integrations/google_drive_apps_script/Code.gs` and `appsscript.json`: authenticated web-app bridge, one configured archive-folder ID, Google Drive resumable upload session creation, storage-capacity check with a 250 MiB reserve, one active upload reservation, and final file-ID/parent/size/SHA-256 verification.
- `server/core/google_drive_archive.py`: cloud-runner client that transfers the media bytes directly to the Drive resumable-upload URL in chunks and requires a verified archive receipt.
- `docs/GOOGLE_DRIVE_APPS_SCRIPT_SETUP.md`: one-time setup and verification instructions.

The user created and deployed the Apps Script web app using Google's automatically managed default project, configured the designated archive folder and private Script Properties, and authorized the requested scopes. The deployment URL and secret are not visible to the repository and must remain private. A manual health-only GitHub Actions job has been added to `.github/workflows/ci.yml`; it checks authenticated bridge reachability and measurable Drive free space without uploading or changing files. The latest code CI run passed, but the health job was skipped on the pull-request event because it is manual-dispatch-only. The first live authenticated health run reached Apps Script and passed the secret check, but Drive rejected the configured archive folder property with an invalid file/folder ID error. This isolates the current blocker to `ARCHIVE_FOLDER_ID` being incorrect or inaccessible to the Apps Script owner account. The URL and bridge secret were accepted. No upload, retrieval, or end-to-end archive verification has occurred. Do not put the secret in chat or source control.

The script checks account storage capacity and refuses new uploads if it cannot verify capacity or if the file plus a 250 MiB reserve will not fit. This is a safeguard, not a guarantee that Drive can never fill: Gmail and Photos may use shared storage and Google can change free quotas. Apps Script quotas are finite and may change; errors must stop the workflow.

## 3A. Thirty-day temporary-render retention

**Status: POLICY GATE IMPLEMENTED; AUTOMATIC CLOUD-EDITOR DELETION NOT CONNECTED.**

Added `server/core/media_retention.py` and tests for the agreed rule: the 30-day clock starts from confirmed Facebook publication; human approval, a Facebook post receipt, and verified Drive archival are mandatory; only a temporary editor render may become eligible; permanent Drive masters are excluded. The module only returns an eligibility decision and never deletes files. The cloud editor provider and its delete API are not yet identified, so no external deletion is implemented or performed.

## 4. Buffer / Facebook

**Status: CONNECTED CHATGPT BUFFER ACCOUNT VERIFIED READ-ONLY; REPOSITORY API CLIENT NOT LIVE-CONNECTED.**

Verified through the connected Buffer account:
- The organization has a Free plan and a limit of 10 scheduled posts per channel.
- The Nature Frontiers SA Facebook Page is connected and not disconnected.
- The current queue schedule has three daily slots, not the five daily content items required by this brief.
- Buffer's API is available on the Free plan and supports Facebook post creation. The repository's direct social OAuth/publishing endpoints have now been removed; its UI is Facebook/Buffer-only and remains scheduling-disabled until a server-side Buffer integration is implemented and tested with approved assets.
- Buffer is the only permitted scheduler. No posts were created, scheduled, or published in this checkpoint.

The cadence requires five daily items plus one weekly documentary (36 content items per seven-day cycle). A rolling queue is required because the connected Free plan permits only 10 scheduled posts at a time. The existing schedule must be revised only after the user approves the times. No queue changes were made. The ChatGPT Buffer connection was successfully queried read-only: the Nature Frontiers SA Facebook Page is connected and not disconnected. This proves the ChatGPT-to-Buffer account connection, not the repository server's API-key connection. The repository still has no Buffer API credential.

A server-side Buffer GraphQL/TUS client is now present in `server/core/buffer_facebook.py`. It supports media upload, Facebook Reel/image draft creation, and custom-time scheduling behind required approval and Drive-file-ID checks. Tests use mocked responses only. No Buffer API key has been added to repository secrets or server environment; no live upload, draft, schedule, or publication has been performed. The UI remains disabled. The client has no trusted approval-record verifier or Drive file/hash verifier. Scheduling remains disabled until both are implemented and tested against real services.

## 5. Real content production

**Status: NOT STARTED.**

No genuine AI-generated wildlife video/image asset, narrated render, final documentary, Reel, or approved educational image package has been created or archived. A passing contract test is not a real media asset and does not establish factual or visual quality.

## 6. Safety and non-actions

No credentials or secrets were written to the repository. No standard Cloud project or billing account was created or activated. The user created and deployed the approved Apps Script default project. The Drive bridge's live health check and upload path remain unverified. No local software was installed. No Buffer posts were created or published. No files were deleted. No production deployment or merge was performed. YouTube is disabled in the publishing router.


See `docs/PROVIDER_AND_STORAGE_EVALUATION.md` for the current provider, runner, Drive and Buffer evidence, including official reference links.


The legacy local clipper and director routers are no longer mounted in `server/main.py`. The old storyboard renderer and stock-media class fail closed. This prevents the previous local/stock/paid path from being mistaken for the new AI-generated cloud workflow.
