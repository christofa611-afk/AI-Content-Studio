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
      "graphic_title": "One of the three approved Facebook hook options",
      "graphic_fact": "Exact text of one factual claim listed below",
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
- Actual image dimensions must match the manifest.
- Every post must point to a validated photo and contain exactly five beats in the mandatory order.
- Every beat requires copy and a 2–4 word on-screen text callout.
- Each daily batch contains exactly two posts, with two different approved still photographs and unique post IDs.
- Each post labels Unsaturated Angle A, B, or C and supplies exactly three Facebook title/thumbnail hooks.
- `graphic_title` must exactly match one of that post's three approved hooks.
- `graphic_fact` must exactly match the text of one evidence-backed `claim_text`; the renderer will not invent or rewrite a biological fact.
- Every factual claim needs an evidence URL and an explicit human-reviewed `supports_claim: true`.
- Each post must carry `human_reviewed: true`. This is an attestation, not automated proof.

On success the pipeline writes `educational_photo_posts.json`, including the still-photo SHA-256, source and rights metadata, five-beat copy, five-beat Facebook caption, selected headline, sourced graphic fact, claim records, and `APPROVAL_REQUIRED` status. It then renders two 1080×1350 PNG graphics into `photo_graphics/` and writes `educational_photo_graphics.json` with graphic hashes, source-photo hashes, captions, and `APPROVAL_REQUIRED` status. The original photograph is fitted inside the graphic without cropping or image synthesis; only typography and a solid information panel are added. The graphic prints the exact source title supporting its selected biological fact and the required photo attribution; the caption and receipt retain the evidence URL. The renderer stops if the source photograph changes after validation, text cannot fit legibly, or attribution cannot fit. It does not send anything to Facebook or Buffer. A human must still inspect the actual image, verify the species/behaviour, check the source against each claim, and confirm the rights grant permits the intended use.

## Relationship to the existing five-beat script

The same five named beats, Unsaturated Angle A/B/C, and exactly three Facebook hooks are required. The photo is one genuine still image; beat copy must not imply that a multi-stage hunt or action is visible when the photograph does not show it. The workflow does not weaken the video-footage manifest, source checks, script checks, or assembly receipt.
