# Nature Frontiers SA — Meta publishing integration

This change adds an opt-in Facebook Page publishing path. It does not replace Buffer,
and it does not enable automatic publishing until the owner configures credentials
and explicitly invokes the API.

## No-cost guardrails

- Uses the existing Python `requests` dependency; no paid SDK or vendor is added.
- Meta API calls do not themselves create a subscription, but Meta can change access,
  quotas, review requirements, or product availability. This is not a guarantee of
  perpetual free service.
- Do not enable any paid Meta, cloud, AI-generation, or hosting product for this path.
- No new cloud hosting is provisioned by this integration.

## Required server environment

Set these on the already-running server's secret configuration, never in source code:

- `META_PAGE_ID`: the numeric Nature Frontiers SA Page ID.
- `META_PAGE_ACCESS_TOKEN`: a Page access token for a person with the Page's
  `CREATE_CONTENT` task and the `pages_manage_posts`, `pages_read_engagement`,
  and `pages_show_list` permissions. Affiliate comment creation also requires the
  `MODERATE` Page task and `pages_manage_engagement` permission.
- Optional `META_GRAPH_VERSION`: defaults to `v27.0`.

The token must be issued by an authorized app and a person with the relevant Page
task. The endpoint fails closed when settings are absent.

## API routes

- `POST /api/facebook/reels`: uploads a Reel with `is_ai_generated=true`, requires
  an explicit AI-generated disclosure in the caption, then creates one allowlisted
  affiliate comment with disclosure.
- `POST /api/facebook/images`: publishes an image with an explicit AI-generated
  disclosure and then creates one allowlisted affiliate comment.

Both routes require the application's existing authenticated API session. They are
manual, request-triggered endpoints; they do not schedule or auto-publish posts.

Media file paths must resolve inside the application's `outputs`, `assets`,
`workspace`, `agent_workspace`, or `videofx_outputs` directories. Paths outside
those directories and symlinks resolving outside them are rejected.

If Meta accepts a post but rejects the affiliate comment, the API reports the post
as published and the comment as not created. Do not blindly retry the publish
request, because that could create a duplicate post.

## Pinning

The integration intentionally reports `comment_pinned=false`. The public Meta
comments API documents comment creation, but this integration does not assume a
supported comment-pin operation. Pin the created comment manually in Facebook if
the Page UI offers that action. Never treat a successful comment creation as a pin.

## Archive

The existing `.github/workflows/drive-archive-roundtrip.yml` remains a separate
manual test. It requires `GOOGLE_DRIVE_BRIDGE_URL` and
`GOOGLE_DRIVE_BRIDGE_TOKEN` GitHub Actions secrets. A passing code CI run does not
prove Drive round-trip success. Run the workflow manually and verify its summary
before claiming archive acceptance.

## Production acceptance checklist

1. Configure the two Meta secrets on the deployed server.
2. Verify the Page token and required Page permissions without exposing the token.
3. Test publishing with an owner-approved private/test asset and inspect the actual
   Page post and native AI label.
4. Verify the first comment, exact affiliate URL, and disclosure on the live post.
5. Pin manually if supported in the Page UI and record the result.
6. Run the Drive archive workflow and verify upload/read-back checksum.
7. Confirm the server has persistent storage, backups, and no paid services enabled.

No production acceptance is granted until all external checks above pass.
