# Google Drive archive bridge — Apps Script setup

**Status: source prepared; user has deployed the Apps Script web app. Live connection and archive verification are still pending.** This bridge uses Google's automatically managed Apps Script default Cloud project. It does not create a separate Cloud project, enable billing, use paid hosting, or invoke a paid API. Google Drive storage and Apps Script free quotas are finite and can change.

## What the bridge does

- Accepts an authenticated request from the project's cloud runner.
- Creates a Google Drive resumable-upload session. The video bytes then travel directly from the runner to Drive in chunks; Apps Script does not proxy the full video.
- Writes only inside the single folder ID stored in Script Properties.
- Checks Drive storage before reserving an upload and keeps a 250 MiB free-space reserve.
- Allows one active upload reservation at a time.
- Verifies the final Drive file ID, parent folder, byte size, upload ID and SHA-256 metadata before returning an archive receipt.
- Fails closed on missing configuration, unknown storage capacity, insufficient space, unsupported file type, invalid request, or Google quota/API errors.

The script runs with the Google account owner's Drive authority. Its OAuth scope is broad (Drive access), but file operations are restricted in code to the configured archive folder; the health check reads only account-wide storage totals. Treat the Apps Script project and deployment secret as sensitive. The Drive REST API is used on Google's Standard Tier, which is enabled at no cost with published quotas and does not require a billing account. Do not opt into the Scaled Tier or attach billing; requests that exceed Standard Tier limits must be allowed to fail/throttle rather than upgrade.

## One-time setup required in your Google account

Google has not granted ChatGPT permission to create or deploy Apps Script projects in your account. Do not share your Google password, OAuth token, or bridge secret in chat.

1. Open [Google Apps Script](https://script.google.com/home) while signed in to the Google account that should hold the archive.
2. Choose **New project**. This creates the default Apps Script project managed by Google. Do not create or select a standard Cloud project.
3. Name it **AI Content Studio Drive Archive**.
4. Replace the starter code in Code.gs with the contents of integrations/google_drive_apps_script/Code.gs in this repository.
5. In **Project Settings**, enable **Show appsscript.json manifest file in editor**. Open the manifest and replace it with integrations/google_drive_apps_script/appsscript.json.
6. In Google Drive, create or choose one dedicated archive folder. Copy its folder ID from the folder URL. Do not use your Drive root.
7. In Apps Script **Project Settings → Script Properties**, add:
   - ARCHIVE_FOLDER_ID = the ID of that one dedicated folder.
   - BRIDGE_SECRET = a new, randomly generated secret of at least 32 characters. Keep it private; do not put it in GitHub source, an issue, or chat.
8. Save the project. Choose **Deploy → New deployment → Web app**:
   - Execute as: **Me**.
   - Who has access: **Anyone**.
   - Deploy and approve the Google Drive and external-request permissions.
   - Anyone can reach the URL, but every operation requires the private secret. Never publish the URL and secret together.
9. Keep the deployment URL and secret private. The existing Release checks workflow now includes a health-only job that runs only when manually dispatched from this project branch. Add the deployment URL as repository secret `GOOGLE_DRIVE_BRIDGE_URL` and the same private secret as `GOOGLE_DRIVE_BRIDGE_TOKEN`. Do not paste either value into chat or source control. The health workflow does not upload, change, or delete files.

Do not paste the secret into this repository or into ChatGPT. The deployment URL is not itself a credential, but should still be treated as private operational configuration.

## Verification before production use

A successful Apps Script deployment is not sufficient. The integration must pass all of these checks:

- Authenticated health request reports the expected archive folder and measurable Drive capacity. If it reports an invalid file/folder ID, correct `ARCHIVE_FOLDER_ID` in Apps Script Script Properties: use only the folder ID segment from the Drive folder URL (not the folder name or full URL), and ensure the Apps Script owner account can open that folder. Save the Script Properties; a new deployment is not required for a property-value correction.
- Invalid/missing token is rejected.
- A small test file uploads to the configured folder.
- Uploading to any other folder is impossible through this bridge.
- A full-size MP4 uploads through the resumable session; SHA-256, byte size, Drive file ID and parent folder are verified.
- Insufficient Drive space, API errors, quota exhaustion and expired sessions fail closed.
- A retrieval check can read the archived file and compare its content hash.

The user has deployed the Apps Script web app. The first authenticated health check reached Apps Script and accepted the bridge secret, but failed because Drive rejected the configured archive folder ID. Correct `ARCHIVE_FOLDER_ID` and rerun the health check before any upload. No real upload, retrieval, deletion, Facebook publication or Buffer scheduling has been performed.

## Retention and storage policy

The project code contains a non-destructive eligibility check for the agreed policy: keep the approved master permanently in Drive; only consider deleting the temporary editor render after 30 days from a verified Facebook publication, and only if Drive archival and human approval are also verified. The policy module never deletes anything.

The temporary editor provider is not yet identified or connected, so automatic deletion from the editor's cloud is **not implemented**. A provider-specific delete API, trusted publication receipt and deletion receipt test are still required.

Drive capacity is finite. New archives must be blocked when available quota cannot fit the next file plus the reserve. This reduces the risk of running out of space but cannot guarantee that the account will never fill, because Gmail and Photos may also consume shared storage and Google may change quotas.
