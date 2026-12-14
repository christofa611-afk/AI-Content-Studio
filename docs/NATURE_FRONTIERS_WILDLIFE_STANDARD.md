> **LEGACY DOCUMENT — NOT THE ACTIVE PRODUCTION BRIEF**
>
> This source-footage standard is retained only for historical context and legacy test compatibility. It is superseded by [docs/PRODUCTION_RULES.md](PRODUCTION_RULES.md) and [docs/ARCHITECTURE_DECISION_AI_WILDLIFE.md](ARCHITECTURE_DECISION_AI_WILDLIFE.md). Do not implement the original-footage-only, local-file, or legacy cadence instructions below for the active project. The active project uses AI-generated wildlife reconstructions, three daily Reels, two daily AI-generated educational image posts, one weekly eight-minute documentary, Facebook only, and Buffer only.

---

# Nature Frontiers SA — Wildlife Production Standard

This standard applies to every Nature Frontiers SA content package. The five-beat story spine is mandatory. YouTube is out of scope.

## Required story spine

Every package must contain these five ordered beats:

1. **BEAT 1: The Cold-Open Clash & Biological Paradox** — open on a documented high-tension predator/prey moment; introduce one verified biological mismatch or advantage with a sourced measurement; end with a question answerable from the documented outcome.
2. **BEAT 2: The Tactical Blueprint — Unsaturated Angle Deep Dive** — explain the verified anatomy, sensory ability, hunting strategy, defence, or ecological mechanism. Identify the chosen unsaturated angle as A, B, or C. Keep the danger grounded in actual biology.
3. **BEAT 3: The Escalation / Predator Counter-Move** — show a documented counter-strategy or ecological complication. Do not invent a chase, attack, reaction, or outcome.
4. **BEAT 4: The Verifiable Climax & Resolution** — use documented field behaviour. Resolve the opening question only when the source record supports the resolution; do not manufacture suspense by withholding or changing facts.
5. **BEAT 5: The Ecosystem Loop & Follow Hook** — end with a specific, evidence-grounded teaser for another predator/prey interaction in the same ecosystem. No generic engagement outro.

## Format timing

The supplied 0:00–3:25 beat timings are the reference timing for a 3–3.5-minute story:
- Beat 1: 0:00–0:15
- Beat 2: 0:15–1:30
- Beat 3: 1:30–2:30
- Beat 4: 2:30–3:15
- Beat 5: final 10 seconds (reference total duration: 3:25)

The five-beat order applies to all formats, but timing and word count must fit the output:
- **15-second Reel:** compress all five beats into a micro-story; do not use the 450–520-word target.
- **3–3.5-minute video:** use the reference timings and approximately 450–520 spoken words.
- **8-minute documentary:** retain the same five-beat order, expand the evidence and ecological explanation, and reserve the final 10 seconds for Beat 5. Do not force the 3:25 timestamps onto an 8-minute edit.
- **Text-led image post:** use the five-beat arc in concise caption/copy form; do not pretend a static image has video timestamps.

## Script presentation

For narrated video scripts, output a three-column table:
**Timestamp | Visual Cue & [On-Screen Text] | Spoken Narration**

Every 1–2 spoken sentences need a specific [VISUAL CUE]. The visual must identify the exact species, habitat, behaviour, or anatomical close-up required. Plan a visible change every 3–5 seconds. Add [ON-SCREEN TEXT] callouts every 3–5 seconds, each with a concise 2–4-word hook, number, or anatomical label. Callouts must be accurate and readable with sound off. In the documentary timeline table, label the corresponding visual rows explicitly as BEAT 1 through BEAT 5; beat headings outside the table do not count as timed coverage. Each row must have exactly three populated columns, a strictly increasing mm:ss timestamp, a specific visual cue, a 2–4-word callout, and spoken narration.

Every script package must also state:
- the exact **Unsaturated Angle (A, B, or C)** fused with the predator/prey story;
- three high-curiosity Facebook title/thumbnail hook options;
- the evidence sources supporting biological claims and measurements;
- footage source and rights/attribution records for every selected clip.

## Eight-minute documentary preflight

The weekly documentary path reads the reviewed `wildlife_manifest.json` and the approved `podcast_script.txt`, then creates `wildlife_documentary_package.json` and adds it to the shared human approval queue. It requires an eight-minute (480-second), 16:9 target; 1,000–1,200 spoken words; the five ordered beats; a three-column timestamp/visual/narration table with 3–5-second visual changes; Beat 5 explicitly represented in the final 10 seconds; three Facebook hooks; sourced claims; explicit human editorial/species and rights review; and at least 480 seconds of distinct source footage. Every timed visual row must include a production-only `[ASSET: id]` and `[SOURCE IN: mm:ss]` marker inside the existing visual-cue column. The next row determines the segment duration; every source range must fit its probed source clip, every selected clip must be used, and the renderer extracts only those mapped ranges in script order. It pads to 1920×1080 without cropping the subject and verifies the resulting silent video track is 480 seconds before adding narration. Before muxing, narration audio must measure 478–480 seconds; the final MP4 is then verified as 480 seconds with a 1920×1080 video stream and an audio stream. The pipeline refuses to reuse or overwrite an existing wildlife final MP4, preventing a stale render from being mistaken for the current script. It records file hashes and source/rights metadata. Before a Reel or documentary package can be created, FFprobe must find a readable video stream and non-zero actual duration; the actual duration must match the manifest within one second, and actual width/height must match exactly. The documentary table must label every timed row with its story beat in the correct reference window: Beat 1 00:00–00:15, Beat 2 00:15–01:30, Beat 3 01:30–02:30, Beat 4 02:30–07:50, and Beat 5 07:50–08:00. Rows must be strictly increasing and spaced 3–5 seconds apart. The package remains `NOT_RENDERED` and `APPROVAL_REQUIRED`; it is not an MP4 and does not publish.

## Evidence and footage gates

- Use scientific species names in the footage record. Species, habitat, and observed behaviour must match the intended scene.
- Record the original source URL and source ID, provider, rights licence, rights holder, and required attribution. A provider name alone is not a rights record.
- Record each biological claim separately with a source title, evidence URL, exact claim, and an explicit human-reviewed confirmation that the source supports it.
- Reject missing species, habitat, behaviour, evidence, or rights information. Do not silently substitute a similar species or generic wildlife clip.
- Keep source footage IDs unique within a package; do not reuse a clip as filler.
- Automated metadata checks do not prove visual species identity, behaviour, or scientific truth. A human/source review is still required before approval.
- Never invent bite force, PSI, speed, decibels, temperature, body mass, or other measurements. Include a number only when the source and measurement context are recorded.

## Production schedule

The channel output targets remain:
- three 15-second, 9:16 Reels per day;
- two educational, text-led African wildlife image posts per day;
- one 8-minute, 16:9 documentary per week.

All assets must be original or appropriately licensed, educational, species-accurate, and reviewed before publishing. This standard does not authorize publishing, external credential use, paid services, local downloads, or deployment.
