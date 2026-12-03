const SERVER_URL = "https://greatgamesguy67alt.pythonanywhere.com";
const API_KEY = "UtilsPoopPeeWhatWhatWasITypingAgainIThinkIForgotOhLookAShinyCloudMyCatIsOnKeyboard0123djijdhbhjiji0123AyooThatsSussyYouRizzSigmaAyooThatDihIsRockSolid";

// 1. Save or overwrite a JSON pool (POST)
async function savePool(poolName, payload) {
  const res = await fetch(`${SERVER_URL}/api/save`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-API-Key": API_KEY
    },
    body: JSON.stringify({ collection_name: poolName, ...payload })
  });
  return res.json();
}

// 2. Update specific fields in an existing pool (PATCH)
async function patchPool(poolName, updates) {
  const res = await fetch(`${SERVER_URL}/api/save`, {
    method: "PATCH",
    headers: {
      "Content-Type": "application/json",
      "X-API-Key": API_KEY
    },
    body: JSON.stringify({ collection_name: poolName, ...updates })
  });
  return res.json();
}

// 3. Load a single JSON pool (GET)
async function loadPool(poolName) {
  const res = await fetch(`${SERVER_URL}/api/pool/${poolName}`, {
    headers: { "X-API-Key": API_KEY }
  });
  return res.json();
}

// 4. Load the manifest index of all pools (GET)
async function loadManifest() {
  const res = await fetch(`${SERVER_URL}/api/manifest`, {
    headers: { "X-API-Key": API_KEY }
  });
  return res.json();
}

// 5. Delete a pool (DELETE)
async function deletePool(poolName) {
  const res = await fetch(`${SERVER_URL}/api/pool/${poolName}`, {
    method: "DELETE",
    headers: { "X-API-Key": API_KEY }
  });
  return res.json();
}

// 6. Upload a file/media from an <input type="file"> (POST)
async function uploadFile(file) {
  const formData = new FormData();
  formData.append("file", file);

  const res = await fetch(`${SERVER_URL}/api/upload`, {
    method: "POST",
    headers: { "X-API-Key": API_KEY },
    body: formData
  });
  return res.json(); // Returns { status, filename, url }
}
