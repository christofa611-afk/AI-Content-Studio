> **LEGACY SCHEMA — NOT THE ACTIVE IMAGE-POST PIPELINE**
>
> This schema describes the former original-photograph-only workflow. It is retained for legacy compatibility and historical tests only. It is superseded by [docs/PRODUCTION_RULES.md](PRODUCTION_RULES.md). The active brief calls for AI-generated educational wildlife image posts with accurate text, factual sources, AI disclosure, and human review.

---

# Educational wildlife photo-post manifest

This workflow is part of the Nature Frontiers SA wildlife mode. It accepts real still photographs only; it does not generate AI art, scrape images, download images, publish posts, or decide whether a licence is legally sufficient.

## File and activation

Place `wildlife_photo_manifest.json` inside the topic workspace, beside `podcast_script.txt`. Each daily photo batch must contain exactly two posts using two different approved still photographs. Set `GENERATE_WILDLIFE_PHOTO_POSTS` to `true` to require this workflow during a pipeline run. If the manifest exists, the workflow runs even when the toggle is false. If the toggle is true and the manifest is missing, the run fails closed.

## Required JSON structure

```json
{
  "photos": [
    {
      "asset_id": "unique-still-id",
      "provider": "Original source/provider",
      "source_id": "Original source asset ID",
      "source_url": "https://source.example/original-photo-page",
      "species_scientific_name": "Panthera leo",
      "habitat": "Specific documented African habitat",
      "observed_behavior": "Precisely describe what the photograph actually shows",
      "rights_license": "Exact licence and applicable commercial-use terms",
      "rights_holder": "Photographer or rights holder",
      "attribution": "Exact attribution required",
      "width": 1200,
      "height": 900,
      "local_path": "approved_media/lion.jpg",
      "alt_text": "Accurate accessible description of the visible photograph"
    }
  ],
  "posts": [
    {
      "post_id": "PHOTO-001",
      "photo_asset_id": "unique-still-id",
      "unsaturated_angle": "A",
      "selected_hook": "One of the three approved Facebook hook options",
      "featured_fact": "Exact text of one factual claim listed below",
      "beats": [
        {
          "label": "BEAT 1: The Cold-Open Clash & Biological Paradox",
          "copy": "A sourced opening hook that describes the actual image without inventing an encounter.",
          "on_screen_text": "REAL BIOLOGY"
        },
        {
          "label": "BEAT 2: The Tactical Blueprint — Unsaturated Angle Deep Dive",
          "copy": "Explain a verified anatomical or sensory mechanism.",
          "on_screen_text": "HIDDEN ADVANTAGE"
        },
        {
          "label": "BEAT 3: The Escalation / Predator Counter-Move",
          "copy": "Explain a documented ecological complication or counter-strategy.",
          "on_screen_text": "SURVIVAL PRESSURE"
        },
        {
          "label": "BEAT 4: The Verifiable Climax & Resolution",
          "copy": "Give the evidence-supported answer; do not invent an event that the still does not show.",
          "on_screen_text": "FIELD EVIDENCE"
        },
        {
          "label": "BEAT 5: The Ecosystem Loop & Follow Hook",
          "copy": "Connect to a documented species interaction in the same ecosystem.",
          "on_screen_text": "NEXT WILD DUEL"
        }
      ],
      "facebook_hook_options": [
        "First high-curiosity title",
        "Second high-curiosity title",
        "Third high-curiosity title"
      ],
      "claims": [
        {
          "claim_id": "claim-001",
          "claim_text": "Exact biological claim used in the post",
          "source_title": "Study or authoritative field source",
          "evidence_url": "https://source.example/research",
          "supports_claim": true
        }
      ],
      "human_reviewed": true
    }
  ]
}
```

The example is a schema illustration, not a verified lion photograph, source, claim, licence, or story. Replace every value with actual reviewed evidence. 

## Fail-closed checks

- Every photo has unique source identifiers and an HTTP(S) source page.
- Species scientific name, exact visible behaviour, habitat, creator/rights-holder, licence, attribution, alt text, and local path are mandatory.
- Image file must exist inside the project workspace and decode as JPEG, PNG, or WebP.
- Actual image dimensions must match the manifest. Original photos must be at least 1000 pixels on the short edge, 1600 pixels on the long edge, and 2 megapixels overall.
- Every post must point to a validated photo and contain exactly five beats in the mandatory order.
- Every beat requires copy and a 2–4 word on-screen text callout.
- Each daily batch contains exactly two posts, with two different approved still photographs and unique post IDs.
- Each post labels Unsaturated Angle A, B, or C and supplies exactly three Facebook title/thumbnail hooks.
- `selected_hook` must exactly match one of that post's three approved hooks.
- `featured_fact` must exactly match the text of one evidence-backed `claim_text`; the renderer will not invent or rewrite a biological fact.
- Every factual claim needs an evidence URL and an explicit human-reviewed `supports_claim: true`.
- Each post must carry `human_reviewed: true`. This is an attestation, not automated proof.

On success the pipeline writes `educational_photo_posts.json` with the original photograph path and SHA-256, source and rights metadata, five-beat copy, a five-beat Facebook caption, selected headline, sourced biological fact, claim records, and `APPROVAL_REQUIRED` status. The final image deliverable is the original approved photograph file only. No crop, resize, overlay, typography, panel, border, filter, collage, AI generation, or image synthesis is applied. The caption contains the selected headline, five beats, photo attribution/source URL, and biological evidence title/URL. It does not send anything to Facebook or Buffer. A human must still inspect the actual image, verify the species/behaviour, check the source against each claim, and confirm the rights grant permits the intended use.

## Relationship to the existing five-beat script

The same five named beats, Unsaturated Angle A/B/C, and exactly three Facebook hooks are required. The photo is one genuine still image; beat copy must not imply that a multi-stage hunt or action is visible when the photograph does not show it. The workflow does not weaken the video-footage manifest, source checks, script checks, or assembly receipt.


## Two daily Reels

Place `wildlife_reels_manifest.json` in the topic workspace to prepare two Reels. It must contain exactly two 15-second Reel records, each with five ordered beats, 30–40 spoken words, Unsaturated Angle A/B/C, exactly three approved Facebook hooks and one selected hook, one or more footage asset IDs from the rights-checked footage records, evidence-backed claims, and `human_reviewed: true`. The pipeline validates the same species, habitat, observed behaviour, source, licence, rights holder and attribution fields as the documentary footage workflow. It writes `wildlife_reel_package.json` with original clip paths, SHA-256 values, captions, five-beat narration, 9:16 intent and `APPROVAL_REQUIRED`. It does not render, upload, schedule or publish Reels.

## Shared approval queue

When a photo or Reel manifest is present, the pipeline creates `wildlife_approval_queue.json`. Photo entries reference the untouched original photograph; Reel entries reference approved source clips and the validated script package. Every item remains `APPROVAL_REQUIRED` and requires a human decision. No publishing action is triggered.
