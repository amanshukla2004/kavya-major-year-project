# GRDH-ED UI — Implementation Plan

Goal: a simple, functional web UI on top of the existing `grdhed` Python
package. Frontend and backend are built as two independent pieces that
only agree on one thing — the API contract in Section 2. That means:
if someone has *only* this plan (no backend code), they can implement
the backend from scratch in any language and the frontend will still work
unmodified, because the frontend only ever talks to the contract, never
to Python internals directly.

---

## 1. Stack (kept deliberately simple)

| Layer | Choice | Why |
|---|---|---|
| Backend | **FastAPI** (Python), thin wrapper around the existing `grdhed` package | Existing logic is already Python — no rewrite, just an HTTP shell. Auto-generates interactive docs at `/docs` for free, which doubles as a contract-testing tool. |
| Frontend | **Plain HTML + CSS + vanilla JS** (no React/build step) | Fewest moving parts. Runs by just opening a file or `python -m http.server`. Easy to later port into a React artifact if you want it prettier. |
| Communication | JSON over REST, via `fetch()` | No websockets needed — every action here is request/response, not streaming. |
| State | In-memory dict on the backend, keyed by `session_id` | The scheme's "shares" are the expensive thing to compute; the frontend shouldn't re-send them, so the backend holds state between "share" and "reconstruct" calls. |

No database, no auth, no framework build tooling. This is a demo tool, not a product — the plan below can grow into one later.

---

## 2. The API contract (build this before touching any code)

This is the single source of truth both sides implement against.

### `POST /api/share`
Runs the sharing/embedding step (`full_pipeline`). Kicks off a session.

**Request**
```json
{
  "image_base64": "iVBORw0KG...",   // PNG, or omit to use the built-in synthetic test image
  "secret_message": "Patient record 88213...",
  "k": 5,
  "n": 6,
  "seed": 7
}
```

**Response**
```json
{
  "session_id": "8f3a1c2e",
  "image_shape": [128, 128],
  "n_groups": 6242,
  "k": 5,
  "n": 6,
  "share_histograms": {
    "cshares": [[counts_0..255], ...],   // one array per share, for the "looks random" chart
    "dshares": [[...], ...],
    "mshares": [[...], ...]
  }
}
```

### `POST /api/reconstruct`
Runs `full_reconstruct` on a chosen subset of shares.

**Request**
```json
{ "session_id": "8f3a1c2e", "which_shares": [0, 1, 3, 4, 5] }
```

**Response**
```json
{
  "image_lossless": true,
  "secret_lossless": true,
  "mse": 0.0,
  "psnr": null,          // null means infinite
  "recovered_image_base64": "iVBORw0KG...",
  "recovered_secret_text": "Patient record 88213: reimbursement approved...",
  "error": null           // e.g. "need exactly k=5 shares, got 4" if the count is wrong
}
```

### `GET /api/verify-all/{session_id}`
Runs the exhaustive "every k-of-n subset" check.

**Response**
```json
{
  "k": 5, "n": 6,
  "results": [
    { "shares": [0,1,2,3,4], "image_lossless": true, "secret_lossless": true },
    { "shares": [0,1,2,3,5], "image_lossless": true, "secret_lossless": true }
  ],
  "all_ok": true
}
```

### `GET /api/formulas?k=5&n=6`
Pure math, no session needed — wraps `formulas.py`.

**Response**
```json
{
  "grdhed": { "ER_o": 3.43, "ER_e": 1.8, "image_owner_expansion": 2.29, "data_hider_expansion": 0.38 },
  "modified_grdhed": { "ER_o": 4.57, "ER_e": 2.4 }
}
```

### `GET /api/health`
`{ "status": "ok" }` — lets the frontend show "backend not running" instead of a silent failure.

---

## 3. Backend implementation plan

*(Skip this section entirely if a backend already implements the contract above — the frontend doesn't care how it's built.)*

1. **Session store** — a plain `dict[str, SessionState]` in memory (fine for a local demo; swap for Redis later if it ever needs to survive restarts or scale).
2. **Image codec helpers** — `numpy array <-> base64 PNG` using `PIL.Image` + `io.BytesIO`, since the browser needs images as base64/URLs, not raw arrays.
3. **Endpoint = thin wrapper**, each one just calls existing package functions:
   - `/api/share` → `preprocess`-free call straight into `full_pipeline(...)`, then store the returned `state` dict under a new `session_id`.
   - `/api/reconstruct` → look up `state`, call `full_reconstruct(state, k, image_shape, which_shares)`.
   - `/api/verify-all` → loop `itertools.combinations`, same as `demo.py` already does.
   - `/api/formulas` → call `grdhed_formulas` / `modified_grdhed_formulas` directly.
4. **CORS middleware** enabled (`fastapi.middleware.cors`) so a frontend served from a different port/file can call it during local dev.
5. **Validation** — reject `which_shares` whose length ≠ `k`, unknown `session_id`, `k > n`, etc., and return them as the `error` field in the JSON rather than raising raw 500s.

Build/test order: implement each endpoint → hit it with FastAPI's auto `/docs` page or `curl` → confirm the JSON matches Section 2 exactly, before writing a line of frontend code.

---

## 4. Frontend implementation plan

### File layout
```
frontend/
  index.html
  style.css
  api.js      ← the "helper" — the only file that knows about the backend
  app.js      ← UI logic, only talks to api.js, never to fetch() directly
```

### `api.js` — the connector layer
This is the piece that answers your question directly: **the rest of the frontend never calls `fetch()` itself.** It only calls these functions. So if the backend isn't ready yet, `app.js` can be built and tested today against a stub version of this same file that returns fake data matching the contract — then later you swap in the real implementation and nothing else changes.

```javascript
// api.js — talks to the backend contract in Section 2. Nothing else in the
// frontend should call fetch() directly; everything goes through here.

const API_BASE = "http://localhost:8000";

async function shareImage({ imageBase64, secretMessage, k, n, seed }) {
  const res = await fetch(`${API_BASE}/api/share`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      image_base64: imageBase64 || null,
      secret_message: secretMessage,
      k, n, seed,
    }),
  });
  if (!res.ok) throw new Error(`share failed: ${res.status}`);
  return res.json(); // { session_id, image_shape, n_groups, share_histograms, ... }
}

async function reconstruct(sessionId, whichShares) {
  const res = await fetch(`${API_BASE}/api/reconstruct`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ session_id: sessionId, which_shares: whichShares }),
  });
  return res.json(); // { image_lossless, secret_lossless, recovered_image_base64, ... }
}

async function verifyAll(sessionId) {
  const res = await fetch(`${API_BASE}/api/verify-all/${sessionId}`);
  return res.json(); // { results, all_ok }
}

async function getFormulas(k, n) {
  const res = await fetch(`${API_BASE}/api/formulas?k=${k}&n=${n}`);
  return res.json(); // { grdhed, modified_grdhed }
}

async function checkHealth() {
  try {
    const res = await fetch(`${API_BASE}/api/health`);
    return res.ok;
  } catch {
    return false; // backend not running — app.js can show a banner
  }
}
```

### `app.js` — UI logic (only calls the functions above)
- On page load: `checkHealth()` → show a red "backend not running" banner if false, so failures are obvious instead of silent.
- "Share" button → `shareImage(...)` → store `session_id` in a simple JS variable, render the share histograms.
- Checkboxes for shares `0..n-1`, "Reconstruct" button disabled unless exactly `k` are checked → `reconstruct(sessionId, selected)` → render recovered image + secret text + green/red lossless badges.
- "Verify all subsets" button → `verifyAll(sessionId)` → render as a simple table.
- `k`/`n` inputs → on change, `getFormulas(k, n)` → update the small stats table live.

### Screens (single page, top to bottom — simplest possible layout)
1. **Setup** — image upload (optional, falls back to synthetic), secret text box, `k`/`n` inputs, "Share" button.
2. **Shares gallery** — histogram thumbnails per share with a "looks random ✅" note.
3. **Reconstruction** — checkboxes to pick which shares "survive," Reconstruct button, side-by-side original vs. recovered image, recovered secret text, lossless badges.
4. **Fault-tolerance table** — every k-of-n combination with ✅/❌.
5. **Formulas** — small live table as `k`/`n` change.

---

## 5. Build order

1. **Lock the contract (Section 2)** — do this even before deciding who writes what. This is the only document both sides need to agree on.
2. **Backend**: implement the 5 endpoints as thin wrappers over the existing `grdhed` package (Section 3). Verify each one via FastAPI's `/docs` page before moving on.
3. **Frontend skeleton**: build `index.html` + `style.css` with the 5 sections and placeholder/dummy data — no `api.js` calls yet, just layout.
4. **Wire `api.js`**: implement the 5 functions above exactly as specified, point at the real backend, connect buttons in `app.js`.
5. **Polish**: loading spinners while awaiting fetch calls, error banners when `error` is non-null in a response, disable buttons until prerequisites are met (e.g. can't reconstruct before sharing).

If the backend genuinely doesn't exist yet and won't for a while, steps 3–4 can still start immediately by writing a **stub `api.js`** that returns hardcoded JSON matching Section 2's shapes — then swapping the stub for the real fetch calls is a one-file change.
