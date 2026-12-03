# GrapeGreen Backend Server & API Guide

**Base Server URL:** `https://pythonanywhere.com`  
**Allowed Origins (CORS):**
* `https://github.io`
* `https://github.io`

---

## 1. Security, Firewall & Rate Limits

Every request passes through `Server.py`'s built-in firewall (`@app.before_request`):

1. **Required Header (`X-API-Key`):** All `/api/*` routes require your matching `X-API-Key` header, or the server returns `401 Unauthorized`.
2. **Bot & Scraper Filtering:** Empty `User-Agent` strings or automated tools (`curl`, `wget`, `python-requests`, `bot`, `crawler`) are blocked with `403 Forbidden` **unless** you pass the whitelisted header:
   * `X-Bot-Title: GrapeGreenBot` (case-insensitive)
3. **Rolling Rate Limits (1.0-Second Window):**
   * **Write / Delete (`POST`, `PATCH`, `DELETE`):** Maximum **3 requests per second** per IP.
   * **Read (`GET`):** Maximum **45 requests per second** per IP.
4. **Automatic Temporary Bans:** Exceeding either rate limit triggers a `429 Too Many Requests` error and logs the offending IP in `banned_ips.json` for **600 seconds (10 minutes)** before automatically unbanning it.

---

## 2. File & Storage Architecture

Instead of reading/writing one giant JSON file, your server uses an indexed pool architecture inside `/home/GreatGamesGuy67Alt/`:

* **`manifest.json`:** Lightweight index tracking `item_count`, `host_ip`, timestamps, and the file path of every active pool.
* **`pools/<collection_name>.json`:** Individual JSON files storing each collection's `RawData`, `AES-256_key`, `salt`, and custom fields.
* **`uploads/<uuid>.<ext>`:** Publicly accessible user media folder (10 MB max per file; allowed types: `png`, `jpg`, `jpeg`, `gif`, `webp`, `mp3`, `wav`, `ogg`, `txt`, `json`).
* **`request_logs.json`:** Stores the 200 most recent API requests (`ip`, `who`, `when`, `secure`, `method`, `collection_id`).

> **Naming Convention:** Collections starting with `User_` (e.g., `User_12345`) are automatically hidden from the **Files & Collections** tab in `admin.html` to protect user data.

---

## 3. API Endpoints Reference

All `/api/*` requests must include:
```http
X-API-Key: <YOUR_API_SECRET>
```

### A. Server Status Check
* **Endpoint:** `GET /`
* **Auth Required:** No (still subject to rate limits & bot filter)
* **Response:**
```json
{
  "status": "online",
  "title": "Main_Storage",
  "host_ip": "127.0.0.1",
  "pool_count": 3
}
```

### B. Load Manifest Index
* **Endpoint:** `GET /api/manifest`
* **Description:** Fetches `manifest.json` without loading the heavy contents of individual pools.

### C. Load a Single Pool
* **Endpoint:** `GET /api/pool/<pool_name>`
* **Description:** Reads only `pools/<pool_name>.json`.
* **Response:**
```json
{
  "collection_name": "lesson_1",
  "data": {
    "RawData": "...",
    "AES-256_key": "...",
    "salt": "..."
  }
}
```

### D. Create or Overwrite a Pool (`POST`)
* **Endpoint:** `POST /api/save`
* **Headers:** `Content-Type: application/json`, `X-API-Key: <KEY>`
* **Body:**
```json
{
  "collection_name": "lesson_1",
  "RawData": "encrypted_payload_here",
  "AES-256_key": "your_key",
  "salt": "your_salt"
}
```
*(If `collection_name` is omitted, the server generates a random `collection_<hex>` ID.)*

### E. Partially Update an Existing Pool (`PATCH`)
* **Endpoint:** `PATCH /api/save`
* **Description:** Merges only the fields you send into an existing pool without erasing untouched keys.
* **Body:**
```json
{
  "collection_name": "lesson_1",
  "RawData": "updated_payload_only"
}
```

### F. Delete a Pool (`DELETE`)
* **Endpoint:** `DELETE /api/pool/<pool_name>`
* **Description:** Deletes `pools/<pool_name>.json` from disk and removes its entry from `manifest.json`.

### G. Upload & Serve Media
* **Upload:** `POST /api/upload` (`multipart/form-data` with form field `"file"` + `X-API-Key` header)
* **View File:** `GET /uploads/<filename>` (Publicly viewable in `<img>` or `<audio>` tags)
* **Delete File:** `DELETE /api/upload/<filename>` (Requires `X-API-Key`)

### H. Admin Logs & Terminal Filesystem
* **Fetch Request Logs:** `GET /api/logs`
* **Filesystem Commands:** `POST /api/fs` with JSON body `{"cmd": "ls" | "mkdir" | "rm", "arg": "<name>", "cwd": "<folder>"}`

---

## 4. Using `API.js` on GitHub Pages

Include `<script src="API.js"></script>` in your HTML file, then call any built-in helper function:

```javascript
// 1. Create or overwrite a pool
await savePool("lesson_1", {
  RawData: "hello_world",
  "AES-256_key": "key123",
  salt: "salt456"
});

// 2. Update specific fields in an existing pool
await patchPool("lesson_1", { RawData: "new_data" });

// 3. Load a single pool
const pool = await loadPool("lesson_1");
console.log(pool.data);

// 4. Load the manifest index
const manifest = await loadManifest();

// 5. Delete a pool
await deletePool("lesson_1");

// 6. Upload an image or audio file
const fileInput = document.getElementById("myFile");
const uploaded = await uploadFile(fileInput.files[0]);
console.log("Public URL:", uploaded.url);
```

---

## 5. Calling the Server From Python (`GrapeGreenBot`)

When making requests from a Python script instead of a browser, include `X-Bot-Title: GrapeGreenBot`:

```python
import requests

SERVER = "https://pythonanywhere.com"
HEADERS = {
    "X-API-Key": "YOUR_API_SECRET",
    "X-Bot-Title": "GrapeGreenBot"
}

# Read manifest
r = requests.get(f"{SERVER}/api/manifest", headers=HEADERS)
print(r.json())

# Save a pool
payload = {"collection_name": "bot_log", "RawData": "online"}
r = requests.post(f"{SERVER}/api/save", json=payload, headers=HEADERS)
print(r.json())
```

---

## 6. Maintenance Checklist (PythonAnywhere)

1. **Monthly Renewal:** Log into PythonAnywhere once a month and click the yellow **`Run until 1 month from today`** button on the **Web** tab so the free web app stays active.
2. **Applying Code Edits:** Whenever you edit `Server.py`, click **Save** in the file editor, then go to the **Web** tab and click the green **`Reload`** button.
3. **Unbanning an IP Early:** Open `/home/GreatGamesGuy67Alt/banned_ips.json` in the **Files** tab and remove the IP entry (or delete the file).
