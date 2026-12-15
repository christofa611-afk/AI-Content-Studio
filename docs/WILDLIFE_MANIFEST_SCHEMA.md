> **LEGACY SCHEMA — NOT THE ACTIVE AI-GENERATION PIPELINE**
>
> This manifest describes the former local source-footage workflow. It is retained for legacy compatibility and historical tests only. It is superseded by [docs/PRODUCTION_RULES.md](PRODUCTION_RULES.md). Do not use it as the active visual-generation specification or add local downloads/FFmpeg processing to satisfy the current brief.

---

# Wildlife manifest required by the Nature Frontiers SA pipeline

When \`WILDLIFE_PRODUCTION_MODE\` is enabled, the pipeline does not use generic AI-generated wildlife video or broad stock-search results. It assembles only local footage files listed in this manifest after metadata and evidence checks pass.

## Location

Create \`wildlife_manifest.json\` inside the topic's project workspace folder, beside \`podcast_script.txt\`. Each \`local_path\` must point to a file inside that same project folder. Absolute paths and paths escaping the project folder are rejected.

## Required structure

\`\`\`json
{
  "footage": [
    {
      "asset_id": "unique-clip-id",
      "provider": "Original provider name",
      "source_id": "Original provider asset ID",
      "source_url": "https://provider.example/original-asset-page",
      "species_scientific_name": "Panthera leo",
      "habitat": "Specific documented African habitat",
      "observed_behavior": "Precisely describe the visible, reviewed behaviour",
      "rights_license": "Exact licence name and applicable terms",
      "rights_holder": "Creator or rights holder",
      "attribution": "Exact attribution required by the licence",
      "duration_seconds": 18,
      "width": 1920,
      "height": 1080,
      "local_path": "approved_media/clip_001.mp4"
    }
  ],
  "claims": [
    {
      "claim_id": "claim-001",
      "claim_text": "Exact biological statement used in narration",
      "source_title": "Study, field report, or authoritative source title",
      "evidence_url": "https://source.example/research",
      "supports_claim": true
    }
  ]
}
\`\`\`

The values above are an illustration of the required fields, not a real source or a claim that a particular clip or licence has been checked. Replace every example with actual reviewed records.

## Script-to-footage mapping for the eight-minute documentary

The three-column script format and five-beat story remain unchanged. The script generator emits `UNASSIGNED` placeholders for these production markers; a human editor must replace them after selecting and reviewing real footage. The placeholders are intentionally rejected by documentary preflight until replaced with actual source references. Each documentary visual-cue cell must additionally include both production markers:

- `[ASSET: unique-clip-id]` — the exact footage record to show for that visual cue.
- `[SOURCE IN: mm:ss]` — the source clip in-point for that timeline segment.

The segment duration is determined by the next script-row timestamp; the final row ends at 08:00. Every timed visual row must map to a selected manifest asset. Every selected asset must be used, and every source in-point plus its segment duration must fit inside the actual probed source clip. This prevents the renderer from simply concatenating unrelated or unused manifest footage.

Example visual-cell annotation (illustrative only):

`BEAT 2 [VISUAL CUE] lion shoulder and mane [ASSET: lion-closeup-01] [SOURCE IN: 00:12] [ON-SCREEN TEXT] [MANE STRUCTURE]`

The renderer extracts only those mapped source ranges, in script order, pads to 1920×1080 without cropping the subject, and verifies the resulting video track is 480 seconds. The assembled track is silent; narration is added in the final render stage. A successful test uses mocked media metadata and is not proof of genuine wildlife footage or rights clearance.

## What the gate checks

- All required source, species, habitat, behaviour, licence, rights-holder, attribution, duration, dimensions, and local-file fields are present.
- Source URLs are valid HTTP(S) URLs.
- Asset IDs, provider source IDs, and source URLs are not duplicated within a package.
- Every claim has an evidence URL and an explicit human-reviewed \`supports_claim: true\` attestation.
- Each local media file exists within the project workspace.
- FFprobe can read the video stream, and actual duration and dimensions match the manifest.
- FFmpeg extracts only the script-mapped source ranges. Weekly documentaries are padded to 1920×1080 (16:9) without cropping; Reels use their separate 9:16 path.

## Human review remains mandatory

This is not computer vision. A human must inspect each clip against its stated species, habitat, and behaviour and inspect the cited source against each claim. A valid licence label or \`supports_claim: true\` field is not proof by itself. Do not mark a record approved until that review is complete.

The pipeline intentionally fails closed if the manifest is absent or incomplete. It does not download media, infer rights, substitute a similar species, or silently fall back to generic footage.
