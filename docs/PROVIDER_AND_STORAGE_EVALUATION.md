# Provider and storage evaluation

**Checked:** 15 December 2026  
**Purpose:** Identify a hosted, no-local-install, zero-budget route without relaxing the production brief.

## AI generation — Agnes AI

The official Agnes AI model catalog lists hosted text, image, and video APIs. It lists `agnes-video-v2.0` at `POST /v1/videos`, and its current free/default access class has an actual video request limit of **1 request per minute**. Its paid Token Plan has a **500 generated-video seconds/day** subscription quota; the public catalog lists Starter at **$4/month**. The free/default tier has no published daily video-seconds allowance in the reviewed catalog.

Project demand is at least **795 seconds of generated video per seven-day week** (480-second documentary + 3 × 15-second Reels × 7 days), before retries, alternate takes, and rejected generations. At a hypothetical 12-second clip length, that is at least 67 generated clips per week. The provider's free/default RPM is known, but its sustained free output allowance and the user's account entitlement are not.

**Decision:** Agnes AI is a viable hosted provider candidate for a controlled free-tier test, not yet a verified production-capacity solution. Do not use a paid Token Plan or assume a temporary $0/second promotion is permanent. No API key was created or connected and no generation request was sent.

Official references:
- https://agnes-ai.com/
- https://github.com/AgnesAI-Labs/AgnesAI-Models/blob/main/MODEL_CATALOG.md
- https://github.com/AgnesAI-Labs/AgnesAI-Models/blob/main/docs/TOKEN_PLAN_FAQ.md

## Free cloud execution — GitHub Actions

The repository is public. GitHub documents standard hosted runners for public repositories as free and unlimited. These are ephemeral cloud VMs (standard Ubuntu runner: 4 CPU, 16 GB RAM, 14 GB SSD in the current runner table), so they can provide temporary cloud processing without installing software on the user's computer or paying for a separate host.

**Decision:** GitHub Actions is a viable ephemeral processing candidate for this public repository, subject to Actions policy, runner limits, safe secrets handling, and media-size/storage checks. It is not persistent storage and does not replace Google Drive.

Official reference: https://docs.github.com/en/actions/reference/runners/github-hosted-runners

## Google Drive — Make Free connector

Make's current Free plan lists:
- 1,000 credits per month.
- At most 2 active scenarios.
- 15-minute minimum scheduled interval.
- 5-minute maximum scenario execution.
- 5 MB maximum file size.
- 512 MB data transfer.

Make maintains a Google Drive integration. One current connection guide says custom OAuth credentials are optional for both connection types and users can sign in with Google; another older/currently indexed guide says Gmail users need a custom Google Cloud OAuth client. This must be checked in the user's actual Make connection flow before claiming that no-Google-Cloud authentication works.

Even if Google sign-in works without a custom project, the Free plan's 5 MB file limit is not suitable for archiving an eight-minute high-quality video master. Its monthly transfer allowance is also tight for the required cadence.

**Decision:** Make Free is not accepted as the final-video Drive archive path. It may be useful for small metadata or approval signals, but that does not satisfy the required final-master archive.

Official references:
- https://www.make.com/pricing
- https://apps.make.com/google-drive

## Buffer / Facebook

Verified:
- Buffer's API is available on the Free plan.
- Free API limits are 1,000 requests per connected channel per 30 days, up to 3,000, with additional shorter windows.
- Buffer's GraphQL API supports Facebook post creation.
- Facebook post metadata supports `type: reel`, `post`, and `story`.
- Buffer's upload service supports images and video; video uploads up to 1 GB. Uploads must be sent from a server. A URL upload requires a public direct file URL, not a login-protected Drive preview/share page.
- The connected Buffer account has a 10-scheduled-post-per-channel queue limit.

A server-side Buffer client has now been added to the repository. It supports TUS media uploads, Facebook-only draft creation, and scheduled posts behind approval/archive-reference gates. Unit tests are included. It has **not** been connected to a live Buffer API key, and no actual asset upload, draft, scheduled post, or Facebook publication has been performed. The UI remains scheduling-disabled.

Important implementation boundary: the Buffer client requires an approval reference and a Drive file ID before it will schedule. It does not independently verify a Drive file's existence or hash. A real Drive archiver must produce and verify that receipt before the scheduling method may be called.

Official references:
- https://developers.buffer.com/guides/authentication.html
- https://developers.buffer.com/guides/hosting-media.html
- https://developers.buffer.com/types/FacebookPostMetadataInput.html
- https://developers.buffer.com/types/CreatePostInput.html
- https://support.buffer.com/articles/using-buffers-api-GtIYIQilz5

## Current architecture conclusion

A promising no-local-install execution component now exists: public-repository GitHub Actions. Agnes AI has a hosted free/default video API, but its sustainable free output quota remains undocumented. Buffer's API is viable and the repository client is implemented with approval gates. The user has deployed a restricted Google Apps Script Drive bridge under the approved default Apps Script project. Its live health check and real archive upload remain unverified, so Drive archiving is not yet accepted for production. No sustainable free video-generation quota has been verified; this remains a primary production blocker.

Do not activate scheduled generation or publishing until the Agnes free quota has been confirmed for the user's account and a full-size Drive archive route is independently proven. No account credentials should be placed in source code.


## Update — 15 December 2026

The user completed the Apps Script web-app deployment, including the approved default Apps Script project, designated archive folder, Script Properties, and Google authorization. A manual, read-only health-check job is now included in the existing GitHub Actions workflow on the PR branch. The job requires repository secrets `GOOGLE_DRIVE_BRIDGE_URL` and `GOOGLE_DRIVE_BRIDGE_TOKEN`; it checks authenticated health and Drive storage reserve only. It does not upload or mutate files. The job has not yet completed a live run.

The official Agnes AI reference still lists Free/default video access at one executable request per minute, but does not publish a sustained free video-seconds allowance. The 500-seconds/day video quota is explicitly a paid Token Plan allowance. Therefore, do not equate the free request rate with guaranteed free production capacity. The reviewed alternatives have not yet been verified against official terms for the required ongoing commercial workload; no replacement provider is approved.
