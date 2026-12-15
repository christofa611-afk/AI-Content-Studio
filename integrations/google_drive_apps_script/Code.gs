/**
 * Google Drive archive bridge for AI-Content-Studio.
 * Runs as the Google account that owns this Apps Script web app.
 * Configure ARCHIVE_FOLDER_ID and BRIDGE_SECRET in Script Properties.
 * Deploy as Execute as Me / Anyone; the shared secret is mandatory.
 * Never log requests, secrets, OAuth tokens, or resumable session URLs.
 */
const K = {
  folder: "ARCHIVE_FOLDER_ID", secret: "BRIDGE_SECRET",
  activeId: "ACTIVE_UPLOAD_ID", activeSize: "ACTIVE_UPLOAD_SIZE",
  activeStarted: "ACTIVE_UPLOAD_STARTED"
};
const MIN_FREE_BYTES = 250 * 1024 * 1024;
const MAX_UPLOAD_BYTES = 5 * 1024 * 1024 * 1024;
const SESSION_LIFETIME_MS = 7 * 24 * 60 * 60 * 1000;
const ALLOWED_MIME_TYPES = [
  "video/mp4", "image/jpeg", "image/png", "image/webp",
  "application/pdf", "application/json", "text/plain"
];

function doPost(e) {
  try {
    if (!e || !e.postData || typeof e.postData.contents !== "string") {
      return jsonResponse({ok:false,error:"A JSON request body is required."});
    }
    const request = JSON.parse(e.postData.contents);
    const secret = PropertiesService.getScriptProperties().getProperty(K.secret);
    if (!secret || typeof request.token !== "string" || !constantTimeEqual(request.token, secret)) {
      return jsonResponse({ok:false,error:"Unauthorized."});
    }
    if (request.action === "health") return jsonResponse(health());
    if (request.action === "init_upload") {
      return jsonResponse(initUpload(request, PropertiesService.getScriptProperties()));
    }
    if (request.action === "verify_upload") {
      return jsonResponse(verifyUpload(request, PropertiesService.getScriptProperties()));
    }
    if (request.action === "abort_upload") {
      return jsonResponse(abortUpload(request, PropertiesService.getScriptProperties()));
    }
    return jsonResponse({ok:false,error:"Unsupported action."});
  } catch (error) {
    return jsonResponse({ok:false,error:safeErrorMessage(error)});
  }
}

function health() {
  const folder = DriveApp.getFolderById(requiredProperty(K.folder));
  const limit = Number(DriveApp.getStorageLimit());
  const used = Number(DriveApp.getStorageUsed());
  if (!Number.isFinite(limit) || !Number.isFinite(used) || limit <= 0 || used < 0) {
    throw new Error("Drive storage capacity could not be verified; archiving is blocked.");
  }
  const free = Math.max(0, limit - used);
  return {
    ok:true, status:free > MIN_FREE_BYTES ? "READY" : "BLOCKED_STORAGE",
    folderName:folder.getName(), storageLimitBytes:limit,
    storageUsedBytes:used, storageFreeBytes:free,
    requiredReserveBytes:MIN_FREE_BYTES
  };
}

function initUpload(request, properties) {
  const name = validateFileName(request.name);
  const mimeType = String(request.mimeType || "");
  const size = Number(request.size);
  const sha256 = String(request.sha256 || "").toLowerCase();
  const uploadId = String(request.uploadId || "");
  if (ALLOWED_MIME_TYPES.indexOf(mimeType) < 0) throw new Error("This file type is not permitted.");
  if (!Number.isSafeInteger(size) || size <= 0 || size > MAX_UPLOAD_BYTES) {
    throw new Error("File size is outside the permitted range.");
  }
  if (!/^[a-f0-9]{64}$/.test(sha256)) throw new Error("A valid SHA-256 checksum is required.");
  if (!/^[A-Za-z0-9_-]{16,80}$/.test(uploadId)) throw new Error("A valid upload ID is required.");

  const lock = LockService.getScriptLock();
  if (!lock.tryLock(10000)) throw new Error("Another archive operation is running. Try again later.");
  try {
    clearExpiredReservation(properties);
    if (properties.getProperty(K.activeId)) {
      throw new Error("An archive upload is already in progress. No second upload was started.");
    }
    const folderId = requiredProperty(K.folder);
    DriveApp.getFolderById(folderId);
    const limit = Number(DriveApp.getStorageLimit());
    const used = Number(DriveApp.getStorageUsed());
    if (!Number.isFinite(limit) || !Number.isFinite(used) || limit <= 0 || used < 0) {
      throw new Error("Drive storage capacity could not be verified; upload refused.");
    }
    const free = Math.max(0, limit - used);
    if (free < size + MIN_FREE_BYTES) {
      throw new Error("Insufficient free Drive storage after the required safety reserve. Upload refused.");
    }

    const metadata = {
      name:name, mimeType:mimeType, parents:[folderId],
      description:"AI-Content-Studio archive; sha256=" + sha256,
      appProperties:{project:"AI-Content-Studio",uploadId:uploadId,sha256:sha256}
    };
    const response = UrlFetchApp.fetch(
      "https://www.googleapis.com/upload/drive/v3/files?uploadType=resumable",
      {
        method:"post", contentType:"application/json; charset=UTF-8",
        payload:JSON.stringify(metadata),
        headers:{
          Authorization:"Bearer " + ScriptApp.getOAuthToken(),
          "X-Upload-Content-Type":mimeType,
          "X-Upload-Content-Length":String(size)
        },
        muteHttpExceptions:true
      }
    );
    const status = response.getResponseCode();
    const sessionUrl = headerValue(response.getHeaders(), "Location");
    if (status !== 200 || !isGoogleUploadSession(sessionUrl)) {
      throw new Error("Google Drive did not create a valid resumable session (HTTP " + status + ").");
    }
    properties.setProperties({
      [K.activeId]:uploadId, [K.activeSize]:String(size), [K.activeStarted]:String(Date.now())
    });
    return {ok:true,uploadId:uploadId,uploadUrl:sessionUrl,chunkSizeBytes:8*1024*1024,
      expiresInSeconds:SESSION_LIFETIME_MS/1000};
  } finally {
    lock.releaseLock();
  }
}

function verifyUpload(request, properties) {
  const uploadId = String(request.uploadId || "");
  const fileId = String(request.fileId || "");
  const expectedSize = Number(properties.getProperty(K.activeSize));
  const expectedSha = String(request.sha256 || "").toLowerCase();
  if (!uploadId || uploadId !== properties.getProperty(K.activeId)) {
    throw new Error("There is no matching active upload reservation.");
  }
  if (!/^[A-Za-z0-9_-]{10,200}$/.test(fileId)) throw new Error("A valid Drive file ID is required.");
  if (!/^[a-f0-9]{64}$/.test(expectedSha)) throw new Error("A valid SHA-256 checksum is required.");

  const folderId = requiredProperty(K.folder);
  const folderFiles = DriveApp.getFolderById(folderId).getFiles();
  let isInsideArchiveFolder = false;
  while (folderFiles.hasNext()) {
    if (folderFiles.next().getId() === fileId) { isInsideArchiveFolder = true; break; }
  }
  if (!isInsideArchiveFolder) throw new Error("The requested file is not inside the designated archive folder.");
  const file = Drive.Files.get(fileId, {
    fields:"id,name,mimeType,size,md5Checksum,parents,trashed,appProperties"
  });
  if (file.trashed === true || (file.parents || []).indexOf(folderId) < 0 ||
      String(file.size) !== String(expectedSize) || !file.appProperties ||
      file.appProperties.uploadId !== uploadId || file.appProperties.sha256 !== expectedSha) {
    throw new Error("Drive file verification failed. The archive is not accepted.");
  }
  const contentBytes = DriveApp.getFileById(fileId).getBlob().getBytes();
  const actualSha = sha256Hex(contentBytes);
  if (contentBytes.length !== expectedSize || actualSha !== expectedSha) {
    throw new Error("Drive read-back content or SHA-256 verification failed. The archive is not accepted.");
  }
  properties.deleteProperty(K.activeId);
  properties.deleteProperty(K.activeSize);
  properties.deleteProperty(K.activeStarted);
  return {
    ok:true, verified:true, contentVerified:true, fileId:file.id, name:file.name, mimeType:file.mimeType,
    size:Number(file.size), md5Checksum:file.md5Checksum || null, sha256:actualSha,
    parentFolderId:folderId, archivedAt:new Date().toISOString()
  };
}

function abortUpload(request, properties) {
  const uploadId = String(request.uploadId || "");
  if (!uploadId || uploadId !== properties.getProperty(K.activeId)) {
    return {ok:true,aborted:false,reason:"No matching active reservation; no file was deleted."};
  }
  properties.deleteProperty(K.activeId);
  properties.deleteProperty(K.activeSize);
  properties.deleteProperty(K.activeStarted);
  return {ok:true,aborted:true,uploadId:uploadId,note:"Reservation cleared only. No Drive file was deleted."};
}
function sha256Hex(bytes) {
  return Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256, bytes)
    .map(function(value){return (value < 0 ? value + 256 : value).toString(16).padStart(2,"0");})
    .join("");
}
function clearExpiredReservation(properties) {
  const started = Number(properties.getProperty(K.activeStarted) || 0);
  if (started && Date.now() - started > SESSION_LIFETIME_MS + 60*60*1000) {
    properties.deleteProperty(K.activeId);
    properties.deleteProperty(K.activeSize);
    properties.deleteProperty(K.activeStarted);
  }
}
function validateFileName(value) {
  const name = String(value || "").trim();
  if (!name || name.length > 180 || name.indexOf("/") >= 0 || name.indexOf("\\") >= 0 || /[\u0000-\u001f\u007f]/.test(name) || name === "." || name === "..") {
    throw new Error("Invalid archive filename.");
  }
  return name;
}
function requiredProperty(key) {
  const value = PropertiesService.getScriptProperties().getProperty(key);
  if (!value || !value.trim()) throw new Error("Required Apps Script configuration is missing: " + key);
  return value.trim();
}
function headerValue(headers, wanted) {
  const key = Object.keys(headers || {}).find(function(item){return item.toLowerCase() === wanted.toLowerCase();});
  return key ? String(headers[key]) : "";
}
function isGoogleUploadSession(value) {
  try {
    return /^https:\/\/www\.googleapis\.com\/upload\/drive\/v3\/files\?uploadType=resumable(?:&|$)/.test(value);
  } catch (_) { return false; }
}
function constantTimeEqual(a,b) {
  if (a.length !== b.length) return false;
  let mismatch = 0;
  for (let i=0;i<a.length;i++) mismatch |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return mismatch === 0;
}
function safeErrorMessage(error) {
  const message = error && error.message ? String(error.message) : "Archive request failed.";
  return message.slice(0,240);
}
function jsonResponse(value) {
  return ContentService.createTextOutput(JSON.stringify(value)).setMimeType(ContentService.MimeType.JSON);
}
