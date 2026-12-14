# Standing project instructions

For every task in this repository, read and obey `docs/PRODUCTION_RULES.md` before proposing, editing, testing, or executing work. Treat it as the controlling project brief. If a user request conflicts with it, stop and ask which requirement has changed; do not silently drift.

## Non-negotiable project boundaries

- Facebook is the only publishing destination; Buffer is the only scheduling/publishing integration.
- Do not build, enable, test, document as active, or invoke YouTube workflows for this project.
- Follow the exact production cadence in `docs/PRODUCTION_RULES.md`.
- Wildlife facts must be sourced and verified. AI-generated wildlife scenes are reconstructions, never proof of a real observed event.
- Keep human approval before any publishing action.
- Preserve approved final masters in Google Drive. Delete temporary working renders only after Drive archival and successful Facebook publication are independently verified.
- Never expose credentials, invent service capabilities, claim tests passed without a real run, or claim a post/upload/deletion succeeded without tool confirmation.
- Honour the zero-budget preference: no paid hosting, Google Cloud, local downloads/installations, or new runtime/dependency architecture unless the user explicitly changes that constraint.
- Do not connect accounts, publish, deploy, merge, or delete user data without explicit authorization.

## Architecture gate

Before implementing media generation, rendering, archiving, or scheduling, verify that every required service has a genuinely available free tier, works without local installation or Google Cloud, supports the required automation, and meets the user's retention and approval rules. If any required capability is unverified or incompatible, document the blocker and stop that implementation path. Do not substitute stock footage, static graphics, mock outputs, or paid services for the requested AI-generated wildlife videos without explicit approval.
