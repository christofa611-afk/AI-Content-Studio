# AI-Generated African Wildlife Education — Controlling Production Rules

**Status:** Binding project brief.  
**Scope:** This fork's wildlife education production workflow.  
**Priority:** These rules override generic AI Content Studio defaults and unrelated upstream workflows.

## 1. Platform and publishing scope

- Publish to **Facebook only**.
- Use **Buffer only** for scheduling and publishing to Facebook.
- **YouTube is explicitly excluded.** No YouTube upload, Shorts, chapters, analytics, OAuth, scheduler, or repurposing workflow may be used or added for this project.
- Do not publish automatically without an explicit human approval state and authorization.
- Never expose, hardcode, log, or commit credentials or access tokens.

## 2. Required cadence and deliverables

The production calendar is exactly:

| Deliverable | Cadence | Format |
|---|---:|---|
| African wildlife documentary | 1 per week | 8 minutes, 16:9 landscape |
| Wildlife Reel | 3 per day | 15 seconds each, 9:16 vertical |
| Educational animal image post | 2 per day | High-quality educational image with text/copy and sourced caption |

This is 5 daily posts plus 1 weekly documentary (36 scheduled content items in a seven-day production week). Do not silently reinterpret this as two Reels per day or add a separate pair of daily videos. If the user explicitly changes the cadence, update this document first.

## 3. Creative and factual standard

- Subject matter: African wildlife, animal biology, survival, predator–prey relationships, and other verifiable animal behaviour.
- Visual target: original, ultra-realistic, natural-looking AI-generated wildlife scenes. Avoid generic illustration, visibly synthetic styling, repetitive filler, and recycled scenes.
- Every biological claim must be supported by reliable, recorded sources. Retain source title, publisher, URL, access date, and the exact claim supported in the production record.
- Verify scientific species identity, habitat, anatomy, behaviour, ecology, and physical continuity. Human review is mandatory; metadata and automated checks are not species recognition.
- Never invent an event, outcome, location, or observed encounter. A generated lion hunt or other generated scene is an **AI-generated visual reconstruction**, not authentic footage or evidence that the event occurred.
- Clearly disclose realistic AI-generated content in the post and follow the current Meta disclosure and recommendation rules.
- Provide original educational value, narration, structure, captions, and meaningful context. Do not imply that AI-generated imagery is genuine wildlife footage.

## 4. Mandatory documentary script structure

Use the five-beat structure:

1. **Cold open — clash and biological paradox (0:00–0:15).**
2. **Tactical blueprint — explain the animal's strategy and the underexplored angle (0:15–1:30).**
3. **Escalation — show the challenge or counter-move (1:30–2:30).**
4. **Verifiable climax and resolution (2:30–3:15).** Answer the opening question near the end.
5. **Ecosystem loop and follow hook.** Close by connecting the behaviour to the wider ecosystem and invite the next episode in the final 10 seconds.

The script must use the three-column structure:

`Timestamp | Visual Cue & [On-Screen Text] | Spoken Narration`

Include:
- Visual cues every 1–2 narration sentences.
- Short 2–4-word on-screen callouts, normally every 3–5 seconds.
- Exactly three Facebook title/thumbnail hooks.
- Explicit Unsaturated Angles A, B, and C.
- A single narrator: natural, clear, unhurried, mature warmth of a passionate wildlife storyteller around 45; pronounce scientific names clearly and do not anthropomorphize animals.
- For the 15-second Reels, compress the five-beat logic and keep narration to 30–40 spoken words maximum.

The five-beat timing above is the established creative structure; do not force the short-form Reel into the documentary's literal minute marks. Use truthful, feasible timestamps appropriate to each deliverable.

## 5. Image and video generation rules

- The final visual assets must be original AI-generated wildlife imagery/video, not stock footage substituted as if it met the brief.
- Do not create or accept a generated scene as documentary evidence of an actual event.
- Maintain species, habitat, lighting, anatomy, scale, and action continuity across shots.
- Reject malformed anatomy, physically impossible movement, species mismatch, wrong habitat, unsupported animal interactions, repeated shots, or scenes that misrepresent the narration.
- Educational image posts must be original high-quality wildlife images with accurate, legible educational text. Ensure spelling and scientific names are correct and readable at mobile size.
- Do not recycle a scene to fill the cadence. Each asset must add distinct educational value.

## 6. Review, approval, rights, and policy

Every package must pass:
1. Source-backed factual review.
2. Species, habitat, anatomy, and behaviour review.
3. Visual quality and continuity review.
4. Narration, captions, spelling, and accessibility review.
5. AI disclosure and Meta policy review.
6. Human approval before Buffer scheduling or Facebook publication.

A generated scene does not require a stock-footage licence, but any external reference image, audio, music, font, or other input asset must have documented rights for the intended use. Never invent a rights record.

## 7. Archive and cleanup

- Google Drive is the required archive for approved final masters and their production records.
- Verify the Drive upload by checking the resulting file identifier and confirming the archived file is accessible before treating archival as complete.
- Preserve the approved final master in Drive.
- Delete only temporary working copies and intermediate renders, and only after both Drive archival and successful Facebook publication have been independently confirmed.
- Never delete the only copy of a final approved master. Preserve scripts, sources, approvals, captions, provenance, and publication receipts.

## 8. Zero-budget and execution constraints

The user's standing preference is strictly zero subscription/hosting spend, with:
- No paid hosting.
- No separately created or standard Google Cloud project.
- Narrow user-approved exception: Google's automatically managed Apps Script default project may be used only for the restricted Google Drive archive bridge. Do not create or switch to a standard project, activate billing, or use a paid API.
- No local downloads or local software/model installations.
- No unapproved deployment, dependencies, or architecture changes.
- A free cloud editor may temporarily process media only if its current free allowance, export rights, automation capability, and retention behaviour are verified.

Open-source code being free does not make its execution free or cloud-hosted. Local MCP servers, local FFmpeg, local TTS models, and local-first AI Content Studio features are incompatible with the no-local-installation constraint unless the user changes it. Do not disguise a local runner or paid cloud quota as a compliant free hosted solution.

If no end-to-end service path meets all constraints, report the exact blocker. Do not claim full automation is possible until AI generation, narration, rendering, Google Drive archiving, Buffer scheduling, Facebook publication confirmation, and safe cleanup are each demonstrated with supported services and real tests.

## 9. Buffer queue behaviour

- Buffer is the sole scheduler/publisher and Facebook is the sole destination.
- Respect the actual connected Buffer plan's queue limits and API quotas. Use a rolling refill process if necessary; never promise that the entire weekly batch can be preloaded when the account limit does not allow it.
- Keep all content in an approval-required state until a human approves it.
- Record the Buffer post identifier and verify the final Facebook publication before cleanup.

## 10. Engineering and reporting discipline

- Reuse existing security, research, script-validation, provenance, approval, and non-destructive workflow work where compatible.
- Do not bolt local-only Kokoro/FFmpeg MCP servers onto a cloud-only design.
- Do not treat mocked tests, synthetic fixture media, or passing metadata validators as proof of real wildlife media quality, factual accuracy, rights clearance, or successful publishing.
- Report exactly what changed, which commit contains it, what was actually tested, and what remains blocked.
- No fake progress, invented integrations, or circular re-planning.
