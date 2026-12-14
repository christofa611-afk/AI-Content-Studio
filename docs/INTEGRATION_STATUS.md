# Integration verification status

**Last checked:** 14 December 2026.  
**Branch:** `fix/security-ci-wildlife-preflight`.

## 1. Code reconciliation

- The prior wildlife path is source-footage based: it requires local media files, original still photographs, manifests, and FFmpeg assembly.
- That path is not the controlling production route for the current AI-generated brief.
- `server/core/ai_wildlife_contract.py` now adds a separate fail-closed contract for the requested AI-generated cadence, source-backed claims, AI disclosure, human review, Facebook-only/Buffer-only destination, Drive master retention, and delayed cleanup.
- Legacy footage/photo validators remain available for their existing tests and are not evidence that the new AI media path exists.
- The YouTube upload endpoint is disabled for this fork. No YouTube publishing action is available through the publishing router.
- This reconciliation is a policy/validation layer only; it does not generate or render media.

## 2. Free hosted AI video generation

**Status: NOT VERIFIED / BLOCKED.**

Free trials and time-limited free model offers are not proof of a sustainable allowance for this project's weekly 8-minute documentary plus three 15-second Reels every day. No provider has been proven here to cover the required duration, retries, export rights, automation, retention, and ongoing free usage. No account has been created and no generation API has been called.

## 3. Google Drive automation

**Status: BLOCKED.**

The Google Drive ChatGPT connector is disabled by administrator policy in this environment. Google's official Drive API quickstarts require a Google Cloud project and OAuth setup. This conflicts with the user's no-Google-Cloud rule. No Drive connection, upload, or archive verification exists.

## 4. Buffer / Facebook

**Status: Buffer account verified; repository integration NOT IMPLEMENTED.**

Verified through the connected Buffer account:
- The organization has a Free plan and a limit of 10 scheduled posts per channel.
- The Nature Frontiers SA Facebook Page is connected and not disconnected.
- The current queue schedule has three daily slots, not the five daily content items required by this brief.
- Buffer's API is available on the Free plan and supports Facebook post creation. The repository's direct social OAuth/publishing endpoints have now been removed; its UI is Facebook/Buffer-only and remains scheduling-disabled until a server-side Buffer integration is implemented and tested with approved assets.
- Buffer is the only permitted scheduler. No posts were created, scheduled, or published in this checkpoint.

The cadence requires five daily items plus one weekly documentary (36 content items per seven-day cycle). A rolling queue is required because the connected Free plan permits only 10 scheduled posts at a time. The existing schedule must be revised only after the user approves the times. No queue changes were made. The Buffer account connected to ChatGPT is not the same as a Buffer API credential installed in this repository's server.

## 5. Real content production

**Status: NOT STARTED.**

No genuine AI-generated wildlife video/image asset, narrated render, final documentary, Reel, or approved educational image package has been created or archived. A passing contract test is not a real media asset and does not establish factual or visual quality.

## 6. Safety and non-actions

No credentials were written to the repository. No Google Cloud project was created. No local software was installed. No Buffer posts were created or published. No files were deleted. No deployment or merge was performed. YouTube is disabled in the publishing router.
